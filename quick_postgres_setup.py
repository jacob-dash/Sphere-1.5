#!/usr/bin/env python3
"""
Quick PostgreSQL setup and test for MyAnimeList Dashboard
"""

import subprocess
import sys
import os

def check_postgresql():
    """Check if PostgreSQL is running and accessible"""
    try:
        # Try to connect with psql command
        result = subprocess.run(['psql', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ PostgreSQL found: {result.stdout.strip()}")
            return True
        else:
            print("❌ PostgreSQL not found in PATH")
            return False
    except FileNotFoundError:
        print("❌ PostgreSQL not installed or not in PATH")
        return False

def create_database():
    """Create the database if it doesn't exist"""
    print("🔧 Creating database...")
    
    # Default connection (usually to 'postgres' database)
    commands = [
        ['psql', '-U', 'postgres', '-c', "CREATE DATABASE myanimelist_dashboard;"],
        ['psql', '-U', 'postgres', '-c', "GRANT ALL PRIVILEGES ON DATABASE myanimelist_dashboard TO postgres;"]
    ]
    
    for cmd in commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ Command successful: {' '.join(cmd)}")
            else:
                print(f"⚠️  Command warning: {result.stderr.strip()}")
        except Exception as e:
            print(f"❌ Command failed: {e}")

def test_connection():
    """Test connection to our database"""
    try:
        import psycopg2
        conn = psycopg2.connect(
            host='localhost',
            port=5432,
            database='myanimelist_dashboard',
            user='postgres',
            password='postgres'
        )
        
        # Test basic query
        cursor = conn.cursor()
        cursor.execute('SELECT version();')
        version = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        print(f"✅ PostgreSQL connection successful!")
        print(f"   Database version: {version[0][:50]}...")
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False

def main():
    print("🐘 PostgreSQL Quick Setup for MyAnimeList Dashboard")
    print("=" * 60)
    
    # Check if PostgreSQL is available
    if not check_postgresql():
        print("\n💡 To install PostgreSQL:")
        print("   1. Download from: https://www.postgresql.org/download/")
        print("   2. Or use Windows package manager: winget install PostgreSQL.PostgreSQL")
        print("   3. Default credentials are usually: user=postgres, password=postgres")
        return False
    
    # Try to create database
    print("\n🔧 Setting up database...")
    create_database()
    
    # Test connection
    print("\n🔍 Testing connection...")
    if test_connection():
        print("\n🎉 PostgreSQL setup complete!")
        print("   Your app will now use PostgreSQL instead of SQLite")
        print("   Start your app with: python run_web.py")
        return True
    else:
        print("\n❌ PostgreSQL setup failed")
        print("   Your app will fall back to SQLite")
        print("   Check PostgreSQL service is running")
        return False

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to continue...")
    sys.exit(0 if success else 1)
