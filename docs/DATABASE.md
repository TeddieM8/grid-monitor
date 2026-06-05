# Database Design - Grid Monitor

PostgreSQL schema, indexing strategy, and optimization for time-series data.

---

## Schema

### readings table

Time-series sensor data.

```sql
CREATE TABLE readings (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(100),
    timestamp TIMESTAMP NOT NULL,
    voltage_v FLOAT,
    current_a FLOAT,
    temperature_c FLOAT,
    power_w FLOAT,
    energy_wh FLOAT,
    
    CONSTRAINT fk_device FOREIGN KEY (device_id) REFERENCES devices(id)
);

-- Indexes for fast queries
CREATE INDEX idx_readings_device_timestamp ON readings (device_id, timestamp DESC);
CREATE INDEX idx_readings_timestamp ON readings (timestamp DESC);
```

### alerts table

Fault and protection events.

```sql
CREATE TABLE alerts (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(100),
    alert_type VARCHAR(50),  -- 'overcurrent', 'overvoltage', 'overtemp', 'efficiency_drop'
    message TEXT,
    severity VARCHAR(20),     -- 'warning', 'critical'
    value_detected FLOAT,     -- What triggered it
    threshold FLOAT,          -- What the limit was
    timestamp TIMESTAMP NOT NULL,
    resolved_at TIMESTAMP,
    
    CONSTRAINT fk_device FOREIGN KEY (device_id) REFERENCES devices(id)
);

CREATE INDEX idx_alerts_device_timestamp ON alerts (device_id, timestamp DESC);
CREATE INDEX idx_alerts_severity ON alerts (severity, timestamp DESC);
```

### forecasts table

ML predictions.

```sql
CREATE TABLE forecasts (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(100),
    forecast_time TIMESTAMP NOT NULL,  -- When forecast was made
    horizon_hours INT,  -- 1, 24, 168 (7d)
    predicted_energy_wh FLOAT,
    predicted_power_w FLOAT,
    model VARCHAR(50),  -- 'persistence', 'linear', 'xgboost', 'lstm'
    confidence FLOAT,
    mape FLOAT,  -- Mean absolute percentage error
    created_at TIMESTAMP DEFAULT NOW(),
    
    CONSTRAINT fk_device FOREIGN KEY (device_id) REFERENCES devices(id)
);

CREATE INDEX idx_forecasts_device_horizon ON forecasts (device_id, horizon_hours, forecast_time DESC);
```

### devices table

Sensor node metadata.

```sql
CREATE TABLE devices (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(200),
    location VARCHAR(500),
    latitude FLOAT,
    longitude FLOAT,
    firmware_version VARCHAR(20),
    panel_specs JSONB,  -- {'pmpp': 10.0, 'voc': 18.0, 'isc': 0.6, 'temp_coeff': -0.004}
    created_at TIMESTAMP DEFAULT NOW(),
    last_reading TIMESTAMP
);

CREATE INDEX idx_devices_last_reading ON devices (last_reading DESC);
```

### maintenance table

Scheduled service records.

```sql
CREATE TABLE maintenance (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(100),
    service_type VARCHAR(100),  -- 'cleaning', 'inspection', 'repair'
    description TEXT,
    performed_at TIMESTAMP,
    notes TEXT,
    
    CONSTRAINT fk_device FOREIGN KEY (device_id) REFERENCES devices(id)
);

CREATE INDEX idx_maintenance_device ON maintenance (device_id, performed_at DESC);
```

---

## Indexing Strategy

Indexes speed up queries at the cost of slower writes.

### Primary Indexes (Essential)

```sql
-- Time-range queries (most common)
CREATE INDEX idx_readings_timestamp ON readings (timestamp DESC);

-- Device + time queries
CREATE INDEX idx_readings_device_timestamp ON readings (device_id, timestamp DESC);

-- Alert filtering
CREATE INDEX idx_alerts_device_timestamp ON alerts (device_id, timestamp DESC);
CREATE INDEX idx_alerts_severity ON alerts (severity, resolved_at);
```

### Secondary Indexes (Optional)

```sql
-- Alert type queries
CREATE INDEX idx_alerts_type ON alerts (alert_type, timestamp DESC);

-- Device lookup
CREATE INDEX idx_devices_location ON devices (location);
```

### Avoid Over-Indexing

Each index:
- Slows INSERT/UPDATE/DELETE
- Uses disk space
- Requires maintenance

Rule: Index only on columns used in WHERE or ORDER BY clauses.

---

## Query Patterns

### Get Latest Reading

```sql
SELECT * FROM readings
WHERE device_id = 'esp32-001'
ORDER BY timestamp DESC
LIMIT 1;
```
**Uses:** `idx_readings_device_timestamp`

### Get Readings Over Time Range

```sql
SELECT * FROM readings
WHERE device_id = 'esp32-001'
  AND timestamp > NOW() - INTERVAL '24 hours'
ORDER BY timestamp DESC;
```
**Uses:** `idx_readings_device_timestamp`

### Get Unresolved Alerts

```sql
SELECT * FROM alerts
WHERE device_id = 'esp32-001'
  AND resolved_at IS NULL
ORDER BY timestamp DESC;
```
**Uses:** `idx_alerts_device_timestamp`

### Get Average Power by Hour

```sql
SELECT
  DATE_TRUNC('hour', timestamp) AS hour,
  device_id,
  AVG(power_w) AS avg_power_w,
  COUNT(*) AS num_readings
FROM readings
WHERE timestamp > NOW() - INTERVAL '7 days'
GROUP BY DATE_TRUNC('hour', timestamp), device_id
ORDER BY hour DESC;
```

---

## Performance Tuning

### 1. Partitioning by Date

For very large tables (>100M rows), partition by month:

```sql
CREATE TABLE readings_2025_01 PARTITION OF readings
  FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE readings_2025_02 PARTITION OF readings
  FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');
```

Benefits:
- Queries on specific months are faster
- Old partitions can be archived/deleted easily

### 2. Connection Pooling

Use PgBouncer or pgpool to limit database connections:

```
max_db_connections = 20
default_pool_size = 10
```

### 3. Autovacuum Configuration

PostgreSQL needs to clean up old rows. For time-series data:

```sql
ALTER TABLE readings SET (
  autovacuum_vacuum_scale_factor = 0.01,  -- Vacuum at 1% bloat
  autovacuum_analyze_scale_factor = 0.005  -- Analyze at 0.5% bloat
);
```

### 4. EXPLAIN ANALYZE

Check query performance:

```sql
EXPLAIN ANALYZE
SELECT * FROM readings
WHERE device_id = 'esp32-001'
  AND timestamp > NOW() - INTERVAL '24 hours'
ORDER BY timestamp DESC
LIMIT 100;
```

Look for:
- Seq Scan (bad, slow) vs Index Scan (good, fast)
- High "actual time" → missing index

### 5. Materialized Views for Reports

Pre-compute expensive aggregations:

```sql
CREATE MATERIALIZED VIEW daily_summary AS
SELECT
  DATE(timestamp) AS date,
  device_id,
  AVG(power_w) AS avg_power_w,
  MAX(power_w) AS peak_power_w,
  SUM(power_w * 3600 / 1000) AS energy_wh  -- Assuming 1 reading/sec
FROM readings
GROUP BY DATE(timestamp), device_id;

-- Refresh daily
REFRESH MATERIALIZED VIEW CONCURRENTLY daily_summary;
```

---

## Retention & Archival

### Keep Recent Data Hot

```sql
-- Delete readings older than 1 year
DELETE FROM readings
WHERE timestamp < NOW() - INTERVAL '1 year'
  AND device_id NOT IN (SELECT id FROM devices WHERE archive = TRUE);

-- Archive to separate table
CREATE TABLE readings_archive_2024 AS
SELECT * FROM readings
WHERE timestamp >= '2024-01-01' AND timestamp < '2025-01-01';
DROP TABLE readings_archive_2024;  -- Or keep if needed
```

### Compression Options

```sql
-- For PostgreSQL 14+, use ZSTD compression
ALTER TABLE readings SET (compression = 'zstd');

-- Re-write table
VACUUM FULL readings;
```

Saves ~70% disk space for time-series data.

---

## Backup Strategy

### Daily Backups

```bash
# Dump to SQL file
pg_dump -U grid_monitor grid_monitor > backup_$(date +%Y%m%d).sql

# Compress
gzip backup_*.sql

# Upload to cloud storage
aws s3 cp backup_*.sql.gz s3://my-backups/
```

### Point-in-Time Recovery

```bash
# Restore to specific time
pg_restore -U grid_monitor -d grid_monitor --recovery-target-time '2025-01-31 14:00:00' backup.sql
```

---

## Monitoring Queries

### Check Table Size

```sql
SELECT
  schemaname,
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Check Index Bloat

```sql
SELECT
  schemaname,
  tablename,
  indexname,
  pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY pg_relation_size(indexrelid) DESC;
```

### Check Slow Queries

Enable slow query log:

```sql
ALTER SYSTEM SET log_min_duration_statement = 1000;  -- Log queries >1s
SELECT pg_reload_conf();
```

View logs:
```bash
tail -f /var/log/postgresql/postgresql.log | grep "duration:"
```

---

## SQLite vs PostgreSQL

### SQLite (Development/Single Node)

Pros:
- Zero setup
- Single file
- No authentication

Cons:
- Limited to 1 writer at a time (slow under load)
- No built-in replication
- Max ~140TB per file

Use for:
- Prototyping
- Single-user projects
- Embedded systems

### PostgreSQL (Production)

Pros:
- Multiple concurrent writers
- Replication & failover
- Advanced features (partitioning, JSONB, etc.)

Cons:
- Setup required
- More resource-intensive

Use for:
- Production systems
- Multiple sensors
- 24/7 uptime requirements

---

## Example: Full Schema Creation

```bash
psql -U postgres -h localhost << 'EOF'
CREATE USER grid_monitor WITH PASSWORD 'your_password';
CREATE DATABASE grid_monitor OWNER grid_monitor;
\c grid_monitor

-- Tables
CREATE TABLE devices (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE readings (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(100) REFERENCES devices(id),
    timestamp TIMESTAMP NOT NULL,
    voltage_v FLOAT,
    current_a FLOAT,
    temperature_c FLOAT,
    power_w FLOAT
);

-- Indexes
CREATE INDEX idx_readings_device_timestamp ON readings (device_id, timestamp DESC);
CREATE INDEX idx_readings_timestamp ON readings (timestamp DESC);

-- Grants
GRANT ALL PRIVILEGES ON DATABASE grid_monitor TO grid_monitor;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO grid_monitor;

EOF
```

---

## References

- **PostgreSQL Docs:** https://www.postgresql.org/docs/
- **PgBouncer:** https://pgbouncer.github.io/
- **pgBackRest:** https://pgbackrest.org/
- **Time-series Best Practices:** https://wiki.postgresql.org/wiki/Timescale

---

**A well-designed database makes everything else faster.**
