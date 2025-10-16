"""
Main Flask application factory.
Implements Azure best practices for web application configuration and monitoring.
"""

import os
import logging
import structlog
from datetime import timedelta

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter, Histogram

from .config import settings
from .database import db_manager, init_database
from ..api import api_bp

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

# Prometheus metrics
request_count = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])


def create_app(config_override=None) -> Flask:
    """
    Application factory with Azure integration.
    Creates and configures Flask application with all necessary components.
    
    Args:
        config_override: Optional configuration override for testing
        
    Returns:
        Flask: Configured Flask application
    """
    app = Flask(__name__)
    
    # Load configuration
    configure_app(app, config_override)
    
    # Setup logging
    configure_logging(app)
    
    # Initialize extensions
    setup_extensions(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Setup error handlers
    setup_error_handlers(app)
    
    # Setup request/response hooks
    setup_hooks(app)
    
    # Initialize database
    with app.app_context():
        init_database()
    
    logger.info("MCPHub application created successfully", extra={
        'app_name': app.name,
        'debug': app.debug,
        'testing': app.testing
    })
    
    return app


def configure_app(app: Flask, config_override=None):
    """Configure Flask application with Azure-optimized settings."""
    
    # Basic Flask configuration
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['DEBUG'] = settings.debug
    app.config['ENV'] = settings.flask_env
    
    # Database configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_size': settings.database_pool_size,
        'pool_timeout': settings.database_pool_timeout,
        'pool_recycle': settings.database_pool_recycle,
        'pool_pre_ping': True
    }
    
    # JWT configuration
    app.config['JWT_SECRET_KEY'] = settings.secret_key
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
    app.config['JWT_ALGORITHM'] = 'HS256'
    
    # CORS configuration
    app.config['CORS_ORIGINS'] = settings.cors_origins
    
    # Azure-specific configuration
    app.config['AZURE_KEY_VAULT_URL'] = settings.azure_key_vault_url
    app.config['AZURE_MANAGED_IDENTITY_CLIENT_ID'] = settings.azure_managed_identity_client_id
    
    # Application version
    app.config['VERSION'] = os.getenv('APP_VERSION', '1.0.0')
    
    # Override with test configuration if provided
    if config_override:
        app.config.update(config_override)


def configure_logging(app: Flask):
    """Configure application logging with structured logging."""
    
    # Set log level based on environment
    log_level = logging.DEBUG if app.debug else logging.INFO
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s %(name)s %(levelname)s %(message)s'
    )
    
    # Configure Flask logger
    app.logger.setLevel(log_level)
    
    # Disable Flask's default request logging in favor of our custom middleware
    werkzeug_logger = logging.getLogger('werkzeug')
    werkzeug_logger.setLevel(logging.WARNING)
    
    # Configure third-party loggers
    logging.getLogger('sqlalchemy.engine').setLevel(
        logging.INFO if app.debug else logging.WARNING
    )
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def setup_extensions(app: Flask):
    """Initialize Flask extensions."""
    
    # CORS
    CORS(app, origins=app.config['CORS_ORIGINS'])
    
    # JWT Manager
    jwt = JWTManager(app)
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({
            'error': 'Token expired',
            'message': 'The JWT token has expired'
        }), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({
            'error': 'Invalid token',
            'message': 'The JWT token is invalid'
        }), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({
            'error': 'Authorization required',
            'message': 'A valid JWT token is required'
        }), 401
    
    # Database migration
    migrate = Migrate(app, db_manager.engine)


def register_blueprints(app: Flask):
    """Register Flask blueprints."""
    app.register_blueprint(api_bp)


def setup_error_handlers(app: Flask):
    """Setup global error handlers."""
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': 'Not found',
            'message': 'The requested resource was not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error("Internal server error", exc_info=True)
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        """Handle unexpected exceptions."""
        logger.error("Unhandled exception", exc_info=True, extra={
            'error_type': type(e).__name__,
            'error_message': str(e)
        })
        
        if app.debug:
            # In debug mode, let the error propagate
            raise e
        
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500


def setup_hooks(app: Flask):
    """Setup request/response hooks for monitoring and logging."""
    
    @app.before_request
    def before_request():
        """Log incoming requests and start timing."""
        request.start_time = request.environ.get('TIMESTAMP', None)
        
        logger.info("Request started", extra={
            'method': request.method,
            'path': request.path,
            'remote_addr': request.remote_addr,
            'user_agent': request.headers.get('User-Agent'),
            'content_length': request.content_length
        })
    
    @app.after_request
    def after_request(response):
        """Log response and record metrics."""
        
        # Calculate request duration
        duration = 0
        if hasattr(request, 'start_time') and request.start_time:
            try:
                import time
                duration = time.time() - float(request.start_time)
            except (ValueError, TypeError):
                duration = 0
        
        # Record Prometheus metrics
        request_count.labels(
            method=request.method,
            endpoint=request.endpoint or 'unknown',
            status=response.status_code
        ).inc()
        
        request_duration.labels(
            method=request.method,
            endpoint=request.endpoint or 'unknown'
        ).observe(duration)
        
        # Log response
        logger.info("Request completed", extra={
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'duration_ms': round(duration * 1000, 2),
            'content_length': response.content_length
        })
        
        return response
    
    @app.route('/health')
    def health_check():
        """Application health check endpoint."""
        try:
            # Check database connectivity
            db_healthy = db_manager.health_check()
            
            health_status = {
                'status': 'healthy' if db_healthy else 'degraded',
                'timestamp': request.environ.get('TIMESTAMP'),
                'version': app.config.get('VERSION'),
                'components': {
                    'database': 'healthy' if db_healthy else 'unhealthy'
                }
            }
            
            if settings.enable_metrics:
                health_status['components']['metrics'] = 'healthy'
            
            status_code = 200 if db_healthy else 503
            return jsonify(health_status), status_code
            
        except Exception as e:
            logger.error("Health check failed", exc_info=True)
            return jsonify({
                'status': 'unhealthy',
                'timestamp': request.environ.get('TIMESTAMP'),
                'error': str(e)
            }), 503
    
    @app.route('/metrics')
    def metrics():
        """Prometheus metrics endpoint."""
        if not settings.enable_metrics:
            return jsonify({'error': 'Metrics disabled'}), 404
        
        return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}
    
    @app.route('/ready')
    def readiness_check():
        """Kubernetes readiness probe endpoint."""
        try:
            # Perform more comprehensive checks for readiness
            db_healthy = db_manager.health_check()
            
            if db_healthy:
                return jsonify({
                    'status': 'ready',
                    'timestamp': request.environ.get('TIMESTAMP')
                }), 200
            else:
                return jsonify({
                    'status': 'not ready',
                    'reason': 'Database not available'
                }), 503
                
        except Exception as e:
            logger.error("Readiness check failed", exc_info=True)
            return jsonify({
                'status': 'not ready',
                'reason': str(e)
            }), 503