#!/usr/bin/env python3
"""
Final verification script for ConsultBae Assignment
Checks all components are working correctly
"""

import subprocess
import sys
import os
import sqlite3
from datetime import datetime

def run_command(cmd, cwd=None):
    """Run a command and return output, exit_code"""
    try:
        result = subprocess.run(
            cmd, 
            shell=True, 
            capture_output=True, 
            text=True, 
            cwd=cwd,
            timeout=30
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return "", "Timeout expired", 1
    except Exception as e:
        return "", str(e), 1

def check_merge_script():
    """Verify the merge script works correctly"""
    print("���������������������������������������������������������������������������������������������🔍 Checking data merge script...")
    stdout, stderr, code = run_command("python scripts/merge_data.py", 
                                       cwd=r"C:\\Users\\prateek\\Desktop\\consultbae_assignment")
    
    if code != 0:
        print(f"��������������������������������������������������������������❌ Merge script failed: {stderr}")
        return False
    
    # Check for expected output
    if "MERGE COMPLETE" not in stdout:
        print("��������������������������������������������������������������❌ Merge script did not complete successfully")
        return False
       
    if "Total unique persons in database:" not in stdout:
        print("��������������������������������������������������������������❌ Merge script missing person count")
        return False
       
    # Extract person count
    for line in stdout.splitlines():
        if "Total unique persons in database:" in line:
            try:
                count = int(line.split(":")[1].strip())
                if count < 60:  # Should be around 64
                    print(f"��������������������������������������������������������������❌ Unexpected person count: {count}")
                    return False
                print(f"��������������������������������������������������������������✅ Merge script working: {count} unique persons")
            except:
                print("��������������������������������������������������������������❌ Could not parse person count")
                return False
   
    return True

def check_database():
    """Verify database contents"""
    print("\n���������������������������������������������������������������������������������������������🔍 Checking database...")
    db_path = r"C:\\Users\\prateek\\Desktop\\consultbae_assignment\\consultbae.db"
    
    if not os.path.exists(db_path):
        print("������������������������������������������������������������Database file not found")
        return False
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check persons table
        cursor.execute("SELECT COUNT(*) FROM persons")
        person_count = cursor.fetchone()[0]
        
        # Check audio_submissions table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='audio_submissions'")
        if not cursor.fetchone():
            print("��������������������������������������������������������������❌ audio_submissions table missing")
            conn.close()
            return False
            
        # Check loudness_db column type
        cursor.execute("PRAGMA table_info(audio_submissions)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        if 'loudness_db' not in columns:
            print("��������������������������������������������������������������❌ loudness_db column missing")
            conn.close()
            return False
            
        col_type = columns['loudness_db'].upper()
        if 'REAL' not in col_type:
            print(f"��������������������������������������������������������������❌ loudness_db type is {col_type}, expected REAL")
            conn.close()
            return False
            
        print(f"��������������������������������������������������������������✅ Database OK: {person_count} persons, loudness_db is {col_type}")
        conn.close()
        return True
        
    except Exception as e:
        print(f"��������������������������������������������������������������❌ Database error: {e}")
        return False

def check_audio_app_syntax():
    """Verify audio app has no syntax errors"""
    print("\n���������������������������������������������������������������������������������������������🔍 Checking audio app syntax...")
    app_path = r"C:\\Users\\prateek\\Desktop\\consultbae_assignment\\webapp\\audio_app.py"
    
    if not os.path.exists(app_path):
        print("��������������������������������������������������������������❌ Audio app file not found")
        return False
        
    stdout, stderr, code = run_command(f"python -m py_compile {app_path}")
    
    if code != 0:
        print(f"��������������������������������������������������������������❌ Audio app has syntax errors: {stderr}")
        return False
        
    print("��������������������������������������������������������������✅ Audio app syntax OK")
    return True

def check_required_files():
    """Verify all required files exist"""
    print("\n���������������������������������������������������������������������������������������������🔍 Checking required files...")
    base_path = r"C:\\Users\\prateek\\Desktop\\consultbae_assignment"
    required_files = [
        "scripts/merge_data.py",
        "webapp/audio_app.py", 
        "requirements.txt",
        "README.md",
        "DATA_QUALITY_REPORT.md",
        "data_quality_report.txt",
        "automation/ConsultBae_Skill_Tagging_Automation_FIXED.json",  # CHANGED TO FIXED FILE
        "GETTING_STARTED.txt",
        "scripts/EXPLANATION_merge_data.md",
        "webapp/EXPLANATION_audio_app.md"
    ]
    
    missing = []
    for f in required_files:
        if not os.path.exists(os.path.join(base_path, f)):
            missing.append(f)
           
    if missing:
        print(f"��������������������������������������������������������������❌ Missing files: {missing}")
        return False
       
    print(f"��������������������������������������������������������������✅ All {len(required_files)} required files present")
    return True

def main():
    print("=" * 60)
    print("CONSULTBAE ASSIGNMENT FINAL VERIFICATION")
    print("=" * 60)
    
    checks = [
        check_required_files,
        check_merge_script,
        check_database,
        check_audio_app_syntax
    ]
    
    passed = 0
    for check in checks:
        if check():
            passed += 1
            
    print("\n" + "=" * 60)
    print(f"VERIFICATION RESULTS: {passed}/{len(checks)} checks passed")
    
    if passed == len(checks):
        print("���������������������������������������������������������������������������������������������🎉 ALL CHECKS PASSED! Assignment is ready for submission.")
        print("\n���������������������������������������������������������������������������������������������📝 Next steps:")
        print("   1. Add your personal experiences to the Stuck Log in README.md")
        print("   2. Record your screen video (6 min max)")
        print("   3. Submit with GitHub repo link and video link")
        return True
    else:
        print("��������������������������������������������������������������❌ Some checks failed. Please fix issues before submission.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)