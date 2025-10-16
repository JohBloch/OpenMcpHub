"""
REST API endpoints for MCP server management.
Implements secure, well-documented endpoints following Azure best practices.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from marshmallow import Schema, fields, ValidationError, validate
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from ..models import McpServer, McpServerType, McpServerStatus
from ..services.mcp_service import McpServerService, McpProtocolError, McpConnectionError
from ..app.database import get_db_session

logger = logging.getLogger(__name__)

# Create Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


# Marshmallow schemas for request validation
class McpServerConfigSchema(Schema):
    """Schema for MCP server configuration validation."""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=255))
    description = fields.Str(missing=None, validate=validate.Length(max=1000))
    server_type = fields.Str(required=True, validate=validate.OneOf([t.value for t in McpServerType]))
    configuration = fields.Dict(missing={})
    endpoint_url = fields.Url(missing=None, validate=validate.Length(max=500))
    port = fields.Int(missing=None, validate=validate.Range(min=1, max=65535))
    use_ssl = fields.Bool(missing=True)
    auth_type = fields.Str(missing=None, validate=validate.OneOf(['basic', 'bearer', 'oauth2', 'certificate']))
    timeout_seconds = fields.Int(missing=30, validate=validate.Range(min=1, max=300))
    max_connections = fields.Int(missing=5, validate=validate.Range(min=1, max=100))
    retry_attempts = fields.Int(missing=3, validate=validate.Range(min=1, max=10))
    health_check_interval = fields.Int(missing=60, validate=validate.Range(min=10, max=3600))


class McpServerUpdateSchema(Schema):
    """Schema for MCP server update validation."""
    description = fields.Str(missing=None, validate=validate.Length(max=1000))
    configuration = fields.Dict(missing=None)
    endpoint_url = fields.Url(missing=None, validate=validate.Length(max=500))
    port = fields.Int(missing=None, validate=validate.Range(min=1, max=65535))
    use_ssl = fields.Bool(missing=None)
    auth_type = fields.Str(missing=None, validate=validate.OneOf(['basic', 'bearer', 'oauth2', 'certificate']))
    timeout_seconds = fields.Int(missing=None, validate=validate.Range(min=1, max=300))
    max_connections = fields.Int(missing=None, validate=validate.Range(min=1, max=100))
    retry_attempts = fields.Int(missing=None, validate=validate.Range(min=1, max=10))
    health_check_interval = fields.Int(missing=None, validate=validate.Range(min=10, max=3600))


def handle_validation_error(e: ValidationError) -> tuple:
    """Handle marshmallow validation errors."""
    return jsonify({
        'error': 'Validation failed',
        'details': e.messages
    }), 400


def handle_database_error(e: Exception) -> tuple:
    """Handle database errors."""
    logger.error(f"Database error: {e}")
    return jsonify({
        'error': 'Database operation failed',
        'message': 'An internal error occurred while processing your request'
    }), 500


def handle_mcp_error(e: Exception) -> tuple:
    """Handle MCP-specific errors."""
    logger.error(f"MCP error: {e}")
    return jsonify({
        'error': 'MCP operation failed',
        'message': str(e)
    }), 400


@api_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for load balancers and monitoring.
    Returns application health status.
    """
    try:
        # Test database connection
        with get_db_session() as db_session:
            db_session.execute("SELECT 1")
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': current_app.config.get('VERSION', '1.0.0')
        }), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'timestamp': datetime.utcnow().isoformat(),
            'error': str(e)
        }), 503


@api_bp.route('/metrics', methods=['GET'])
def metrics():
    """
    Prometheus metrics endpoint.
    Returns application metrics for monitoring.
    """
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}


@api_bp.route('/servers', methods=['GET'])
@jwt_required()
async def list_servers():
    """
    List all registered MCP servers.
    
    Query Parameters:
        status: Filter by server status (optional)
        server_type: Filter by server type (optional)
    """
    try:
        status = request.args.get('status')
        server_type = request.args.get('server_type')
        
        # Validate status parameter
        if status and status not in [s.value for s in McpServerStatus]:
            return jsonify({
                'error': 'Invalid status parameter',
                'valid_values': [s.value for s in McpServerStatus]
            }), 400
        
        # Validate server_type parameter
        if server_type and server_type not in [t.value for t in McpServerType]:
            return jsonify({
                'error': 'Invalid server_type parameter',
                'valid_values': [t.value for t in McpServerType]
            }), 400
        
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            servers = service.get_servers(status=status)
            
            # Filter by server type if specified
            if server_type:
                servers = [s for s in servers if s.server_type == server_type]
            
            return jsonify({
                'servers': [server.to_dict() for server in servers],
                'total': len(servers)
            }), 200
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers', methods=['POST'])
@jwt_required()
async def create_server():
    """
    Register a new MCP server.
    
    Request Body:
        JSON object with server configuration
    """
    try:
        # Validate request data
        schema = McpServerConfigSchema()
        try:
            data = schema.load(request.json)
        except ValidationError as e:
            return handle_validation_error(e)
        
        # Add created_by from JWT token
        data['created_by'] = get_jwt_identity()
        
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            server = await service.register_server(data)
            
            logger.info(f"Created MCP server '{server.name}' (ID: {server.id})")
            
            return jsonify({
                'message': 'Server registered successfully',
                'server': server.to_dict()
            }), 201
    
    except IntegrityError:
        return jsonify({
            'error': 'Server name already exists',
            'message': 'A server with this name is already registered'
        }), 409
    
    except (McpProtocolError, McpConnectionError) as e:
        return handle_mcp_error(e)
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers/<int:server_id>', methods=['GET'])
@jwt_required()
async def get_server(server_id: int):
    """
    Get details of a specific MCP server.
    
    Path Parameters:
        server_id: ID of the server to retrieve
    """
    try:
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            server = service.get_server(server_id)
            
            if not server:
                return jsonify({
                    'error': 'Server not found',
                    'message': f'No server found with ID {server_id}'
                }), 404
            
            return jsonify({
                'server': server.to_dict()
            }), 200
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers/<int:server_id>', methods=['PUT'])
@jwt_required()
async def update_server(server_id: int):
    """
    Update an existing MCP server configuration.
    
    Path Parameters:
        server_id: ID of the server to update
        
    Request Body:
        JSON object with fields to update
    """
    try:
        # Validate request data
        schema = McpServerUpdateSchema()
        try:
            data = schema.load(request.json)
            # Remove None values
            data = {k: v for k, v in data.items() if v is not None}
        except ValidationError as e:
            return handle_validation_error(e)
        
        if not data:
            return jsonify({
                'error': 'No valid fields to update',
                'message': 'Request body must contain at least one valid field'
            }), 400
        
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            server = await service.update_server(server_id, data)
            
            if not server:
                return jsonify({
                    'error': 'Server not found',
                    'message': f'No server found with ID {server_id}'
                }), 404
            
            logger.info(f"Updated MCP server '{server.name}' (ID: {server.id})")
            
            return jsonify({
                'message': 'Server updated successfully',
                'server': server.to_dict()
            }), 200
    
    except (McpProtocolError, McpConnectionError) as e:
        return handle_mcp_error(e)
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers/<int:server_id>', methods=['DELETE'])
@jwt_required()
async def delete_server(server_id: int):
    """
    Delete an MCP server and cleanup its connections.
    
    Path Parameters:
        server_id: ID of the server to delete
    """
    try:
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            
            # Check if server exists
            server = service.get_server(server_id)
            if not server:
                return jsonify({
                    'error': 'Server not found',
                    'message': f'No server found with ID {server_id}'
                }), 404
            
            server_name = server.name
            success = await service.delete_server(server_id)
            
            if success:
                logger.info(f"Deleted MCP server '{server_name}' (ID: {server_id})")
                return jsonify({
                    'message': 'Server deleted successfully'
                }), 200
            else:
                return jsonify({
                    'error': 'Failed to delete server',
                    'message': 'An error occurred while deleting the server'
                }), 500
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers/<int:server_id>/health', methods=['POST'])
@jwt_required()
async def check_server_health(server_id: int):
    """
    Perform health check on a specific MCP server.
    
    Path Parameters:
        server_id: ID of the server to health check
    """
    try:
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            server = service.get_server(server_id)
            
            if not server:
                return jsonify({
                    'error': 'Server not found',
                    'message': f'No server found with ID {server_id}'
                }), 404
            
            # Perform health check
            is_healthy = await service._health_check(server)
            
            # Update server status
            new_status = McpServerStatus.ACTIVE.value if is_healthy else McpServerStatus.ERROR.value
            await service.update_server(server_id, {'status': new_status})
            
            return jsonify({
                'server_id': server_id,
                'server_name': server.name,
                'healthy': is_healthy,
                'status': new_status,
                'timestamp': datetime.utcnow().isoformat()
            }), 200
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/servers/<int:server_id>/logs', methods=['GET'])
@jwt_required()
async def get_server_logs(server_id: int):
    """
    Get logs for a specific MCP server.
    
    Path Parameters:
        server_id: ID of the server
        
    Query Parameters:
        level: Filter by log level (optional)
        limit: Maximum number of logs to return (default: 100, max: 1000)
        offset: Number of logs to skip (default: 0)
    """
    try:
        # Parse query parameters
        level = request.args.get('level')
        limit = min(int(request.args.get('limit', 100)), 1000)
        offset = int(request.args.get('offset', 0))
        
        with get_db_session() as db_session:
            service = McpServerService(db_session)
            server = service.get_server(server_id)
            
            if not server:
                return jsonify({
                    'error': 'Server not found',
                    'message': f'No server found with ID {server_id}'
                }), 404
            
            # Query logs
            query = db_session.query(server.logs.__class__).filter_by(server_id=server_id)
            
            if level:
                query = query.filter_by(level=level.upper())
            
            query = query.order_by(server.logs.__class__.timestamp.desc())
            logs = query.offset(offset).limit(limit).all()
            
            return jsonify({
                'server_id': server_id,
                'logs': [log.to_dict() for log in logs],
                'total': len(logs),
                'offset': offset,
                'limit': limit
            }), 200
    
    except ValueError as e:
        return jsonify({
            'error': 'Invalid parameter',
            'message': str(e)
        }), 400
    
    except Exception as e:
        return handle_database_error(e)


@api_bp.route('/server-types', methods=['GET'])
def get_server_types():
    """
    Get list of supported MCP server types and their configurations.
    """
    server_types = {
        McpServerType.FILE.value: {
            'name': 'File MCP Server',
            'description': 'Access and manage local file systems',
            'required_config': ['base_path'],
            'optional_config': ['allowed_extensions', 'max_file_size', 'readonly']
        },
        McpServerType.DATABASE.value: {
            'name': 'Database MCP Server',
            'description': 'Connect to databases and execute queries',
            'required_config': ['host', 'database', 'username'],
            'optional_config': ['port', 'ssl_mode', 'connection_timeout']
        },
        McpServerType.KAFKA.value: {
            'name': 'Confluent Kafka MCP Server',
            'description': 'Connect to Kafka clusters for message streaming',
            'required_config': ['bootstrap_servers'],
            'optional_config': ['security_protocol', 'sasl_mechanism', 'consumer_group']
        },
        McpServerType.CONFLUENCE.value: {
            'name': 'Confluence MCP Server',
            'description': 'Access Confluence pages and content',
            'required_config': ['base_url', 'username'],
            'optional_config': ['space_key', 'page_limit']
        }
    }
    
    return jsonify({
        'server_types': server_types
    }), 200


# Error handlers
@api_bp.errorhandler(ValidationError)
def handle_validation_error_handler(e):
    return handle_validation_error(e)


@api_bp.errorhandler(McpProtocolError)
def handle_mcp_protocol_error(e):
    return handle_mcp_error(e)


@api_bp.errorhandler(McpConnectionError)
def handle_mcp_connection_error(e):
    return handle_mcp_error(e)