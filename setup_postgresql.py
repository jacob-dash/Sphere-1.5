#!/usr/bin/env python3
"""
PostgreSQL Setup for MyAnimeList Dashboard
This script helps set up PostgreSQL database connection.
"""

import os
import sys

def setup_postgresql():
    """Setup PostgreSQL connection"""
    print("🐘 PostgreSQL Setup for MyAnimeList Dashboard")
    print("=" * 50)
    
    # Default PostgreSQL settings
    default_host = "localhost"
    default_port = "5432"
    default_database = "myanimelist_dashboard"
    default_user = "postgres"
    
    print("Please provide your PostgreSQL connection details:")
    print("(Press Enter to use default values shown in brackets)")
    print()
    
    host = input(f"Host [{default_host}]: ").strip() or default_host
    port = input(f"Port [{default_port}]: ").strip() or default_port
    database = input(f"Database name [{default_database}]: ").strip() or default_database
    user = input(f"Username [{default_user}]: ").strip() or default_user
    password = input("Password: ").strip()
    
    if not password:
        print("⚠️  No password provided. Using default 'postgres'")
        password = "postgres"
    
    # Construct connection URL
    database_url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
    
    print("\n🔧 Configuration:")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Database: {database}")
    print(f"   User: {user}")
    print(f"   Connection URL: postgresql://{user}:***@{host}:{port}/{database}")
    
    # Test connection
    print("\n🔍 Testing PostgreSQL connection...")
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )
        conn.close()
        print("✅ PostgreSQL connection successful!")
        
        # Set DATABASE_URL in .env, keeping every other setting (MAL credentials etc.)
        lines = []
        if os.path.exists('.env'):
            with open('.env', encoding='utf-8') as f:
                lines = [line for line in f.read().splitlines()
                         if not line.strip().startswith('DATABASE_URL=')]
        lines.append(f"DATABASE_URL={database_url}")

        with open('.env', 'w', encoding='utf-8') as f:
            f.write("\n".join(lines) + "\n")
        
        print("✅ Configuration saved to .env file")
        print("\n🚀 Setup complete! You can now run:")
        print("   python run_web.py")
        
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        print("\n💡 Troubleshooting:")
        print("   1. Make sure PostgreSQL is installed and running")
        print("   2. Check if the database exists")
        print("   3. Verify username and password")
        print("   4. Check if PostgreSQL is accepting connections")
        return False

def create_database_if_not_exists():
    """Create database if it doesn't exist"""
    print("\n🏗️  Creating database if it doesn't exist...")
    
    # This would require more complex setup
    print("   Please create the database manually in PostgreSQL:")
    print("   CREATE DATABASE myanimelist_dashboard;")

if __name__ == "__main__":
    success = setup_postgresql()
    if not success:
        print("\n⚠️  Setup incomplete. You can still use SQLite as fallback.")
        print("   Or fix PostgreSQL connection and run this script again.")
    
    sys.exit(0 if success else 1)
