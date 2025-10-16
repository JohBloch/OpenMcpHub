## Database fejlfinding og clean restart

Denne guide hjælper dig med at starte forfra hvis MariaDB i Docker ikke opretter tabeller.

### 1. Stop og fjern containere
```bash
docker compose down
```

### 2. Slet vedvarende volumes (ADVARSEL: data slettes)
```bash
docker volume rm openmcphub_mariadb_data || true
```

Eller list alle volumes:
```bash
docker volume ls | grep openmcphub
```

### 3. Byg backend igen (for at sikre nye requirements er installeret)
```bash
docker compose build backend
```

### 4. Start kun database først
```bash
docker compose up -d database
```
Vent til health er OK:
```bash
docker compose ps database
```

### 5. Start backend
```bash
docker compose up -d backend
```

### 6. Se backend logs for init beskeder
```bash
docker compose logs --tail=120 backend
```
Forvent at se linjer omtrent som:
```
Initializing database with URL: mysql+pymysql://...
Preparing to create tables: ['mcp_servers', ...]
Database tables created/verified: [...]
```

### 7. Verificer tabeller
```bash
docker compose exec database mariadb -umcphub_user -pmcphub_password -e "USE mcphub; SHOW TABLES;"
```

### 8. Hvis stadig tomt
Force init:
```bash
curl -X POST http://localhost:8000/api/v1/db/init
```

### 9. Miljøvariabler
Kontrollér at backend faktisk får den korrekte DATABASE_URL (ikke localhost):
```bash
docker compose exec backend sh -c 'echo $DATABASE_URL'
```

### 10. Hyppige årsager
| Problem | Løsning |
|---------|---------|
| Forkert host i URL | Skal være database når backend kører i Docker |
| Volumes holder gammel struktur | Slet named volume og start forfra |
| Manglende driver (pymysql/sqlmodel) | Rebuild backend image efter ændring i requirements |
| Ingen modeller registreret | Sørg for models/__init__.py importeres før init (sker automatisk) |

### 11. Ekstra debug
```bash
docker compose exec backend python -c "from models import Base; print(Base.metadata.tables.keys())"
```

### 12. Kør lokal inspektionsscript (host)
```bash
export DATABASE_URL="mysql+pymysql://mcphub_user:mcphub_password@127.0.0.1:3306/mcphub"
python scripts/db_inspect.py
```

---

Opdateret efter tilføjelse af SQLModel understøttelse og init logging.