"""
Database Schema and Helper Functions

Manages SQLite/PostgreSQL database connections and schema creation.
"""

import sqlite3
import os
from datetime import datetime


class Database:
    """Database connection and schema management."""
    
    def __init__(self, db_path='grid_monitor.db'):
        """Initialize database connection."""
        self.db_path = db_path
        self.conn = None
        self.init_connection()
        self.create_schema()
    
    def init_connection(self):
        """Create database connection."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        print(f"[*] Connected to database: {self.db_path}")
    
    def create_schema(self):
        """Create tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Readings table (time-series sensor data)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id VARCHAR(100),
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                voltage_v REAL,
                current_a REAL,
                temperature_c REAL,
                power_w REAL,
                energy_wh REAL
            )
        """)
        
        # Create indexes for fast queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_readings_device_timestamp 
            ON readings (device_id, timestamp DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_readings_timestamp 
            ON readings (timestamp DESC)
        """)
        
        # Alerts table (faults and protection events)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id VARCHAR(100),
                alert_type VARCHAR(50),
                message TEXT,
                severity VARCHAR(20),
                value_detected REAL,
                threshold REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                resolved_at DATETIME
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_device_timestamp 
            ON alerts (device_id, timestamp DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_alerts_severity 
            ON alerts (severity, timestamp DESC)
        """)
        
        # Forecasts table (ML predictions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id VARCHAR(100),
                forecast_time DATETIME,
                horizon_hours INTEGER,
                predicted_energy_wh REAL,
                predicted_power_w REAL,
                model VARCHAR(50),
                confidence REAL,
                mape REAL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_forecasts_device_horizon 
            ON forecasts (device_id, horizon_hours, forecast_time DESC)
        """)
        
        # Devices table (sensor node metadata)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id VARCHAR(100) PRIMARY KEY,
                name VARCHAR(200),
                location VARCHAR(500),
                latitude REAL,
                longitude REAL,
                firmware_version VARCHAR(20),
                panel_specs TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_reading DATETIME
            )
        """)
        
        # Maintenance table (service records)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id VARCHAR(100),
                service_type VARCHAR(100),
                description TEXT,
                performed_at DATETIME,
                notes TEXT,
                FOREIGN KEY (device_id) REFERENCES devices(id)
            )
        """)
        
        self.conn.commit()
        print("[*] Database schema initialized")
    
    def insert_reading(self, reading):
        """
        Insert a sensor reading into the database.
        
        Args:
            reading: dict with keys:
                - device_id
                - voltage_v
                - current_a
                - temperature_c
                - power_w
                - energy_wh (optional)
                - timestamp (optional, defaults to now)
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO readings 
            (device_id, timestamp, voltage_v, current_a, temperature_c, power_w, energy_wh)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            reading.get('device_id'),
            reading.get('timestamp', datetime.now().isoformat()),
            reading.get('voltage_v'),
            reading.get('current_a'),
            reading.get('temperature_c'),
            reading.get('power_w'),
            reading.get('energy_wh')
        ))
        
        self.conn.commit()
    
    def insert_alert(self, alert):
        """
        Insert an alert into the database.
        
        Args:
            alert: dict with keys:
                - device_id
                - alert_type
                - message
                - severity
                - value_detected
                - threshold
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO alerts 
            (device_id, alert_type, message, severity, value_detected, threshold, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            alert.get('device_id'),
            alert.get('alert_type'),
            alert.get('message'),
            alert.get('severity'),
            alert.get('value_detected'),
            alert.get('threshold'),
            datetime.now().isoformat()
        ))
        
        self.conn.commit()
    
    def get_latest_reading(self, device_id=None):
        """Get the most recent reading."""
        cursor = self.conn.cursor()
        
        if device_id:
            cursor.execute("""
                SELECT * FROM readings
                WHERE device_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (device_id,))
        else:
            cursor.execute("""
                SELECT * FROM readings
                ORDER BY timestamp DESC
                LIMIT 1
            """)
        
        return cursor.fetchone()
    
    def get_readings(self, hours=2, device_id=None, limit=1000):
        """Get historical readings."""
        cursor = self.conn.cursor()
        
        query = """
            SELECT * FROM readings
            WHERE timestamp > datetime('now', '-' || ? || ' hours')
        """
        params = [hours]
        
        if device_id:
            query += " AND device_id = ?"
            params.append(device_id)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        return cursor.fetchall()
    
    def get_alerts(self, limit=20, severity=None, device_id=None):
        """Get recent alerts."""
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM alerts WHERE 1=1"
        params = []
        
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        
        if device_id:
            query += " AND device_id = ?"
            params.append(device_id)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        return cursor.fetchall()
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            print("[*] Database connection closed")


if __name__ == '__main__':
    # Test database operations
    db = Database()
    
    # Insert test reading
    test_reading = {
        'device_id': 'esp32-001',
        'voltage_v': 12.1,
        'current_a': 1.2,
        'temperature_c': 28.5,
        'power_w': 14.5
    }
    
    db.insert_reading(test_reading)
    print("[*] Test reading inserted")
    
    # Insert test alert
    test_alert = {
        'device_id': 'esp32-001',
        'alert_type': 'overcurrent',
        'message': 'Current exceeded threshold',
        'severity': 'warning',
        'value_detected': 5.5,
        'threshold': 5.0
    }
    
    db.insert_alert(test_alert)
    print("[*] Test alert inserted")
    
    # Query data
    latest = db.get_latest_reading()
    print(f"[*] Latest reading: V={latest['voltage_v']}V, I={latest['current_a']}A")
    
    db.close()
