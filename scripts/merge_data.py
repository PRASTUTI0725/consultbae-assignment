import sqlite3
import pandas as pd
import re
from datetime import datetime
import os

def normalize_phone(phone):
    """Normalize phone number to digits only, preserving leading +"""
    if pd.isna(phone) or phone == '':
        return None
    phone_str = str(phone).strip()
    # Remove all non-digit except leading +
    if phone_str.startswith('+'):
        return '+' + re.sub(r'[^\d]', '', phone_str[1:])
    else:
        return re.sub(r'[^\d]', '', phone_str)

def normalize_email(email):
    """Normalize email address"""
    if pd.isna(email) or email == '':
        return None
    return str(email).strip().lower()

def normalize_name(name):
    """Normalize name for comparison"""
    if pd.isna(name) or name == '':
        return None
    # Convert to lowercase, strip whitespace, collapse multiple spaces
    return re.sub(r'\s+', ' ', str(name).lower().strip())

def normalize_city(city):
    """Normalize city name"""
    if pd.isna(city) or city == '':
        return None
    # Convert to lowercase, strip whitespace
    return str(city).lower().strip()

def parse_date(date_str):
    """Parse various date formats to YYYY-MM-DD"""
    if pd.isna(date_str) or date_str == '':
        return None
    
    date_str = str(date_str).strip()
    
    # Try various formats
    formats = [
        '%Y-%m-%d',      # 2026-08-08
        '%d-%m-%Y',      # 08-08-2026
        '%d-%b-%Y',      # 08-Aug-2026
        '%b %d, %Y',     # Aug 08, 2026
        '%d/%m/%Y',      # 08/08/2026
        '%m/%d/%Y',      # 08/08/2026
        '%d-%b-%y',      # 08-Aug-26
        '%Y/%m/%d',      # 2026/08/08
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    # If none worked, try to extract numbers
    # Handle formats like "7 Jul 2026" or "19 Jul 2026"
    parts = date_str.split()
    if len(parts) == 3:
        day, month, year = parts
        month_map = {
            'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04', 'may': '05', 'jun': '06',
            'jul': '07', 'aug': '08', 'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
        }
        month_lower = month.lower()[:3]
        if month_lower in month_map and day.isdigit() and year.isdigit():
            return f"{year}-{month_map[month_lower]}-{day.zfill(2)}"
    
    # If still no luck, return original
    return date_str

def normalize_skills(skills_str):
    """Normalize skills string"""
    if pd.isna(skills_str) or skills_str == '':
        return None
    # Convert to lowercase, strip whitespace
    return str(skills_str).lower().strip()

def parse_rate(rate_str):
    """Parse rate string - keep as is for now"""
    if pd.isna(rate_str) or rate_str == '':
        return None
    return str(rate_str).strip()

def parse_status(status_str):
    """Parse status string"""
    if pd.isna(status_str) or status_str == '':
        return None
    return str(status_str).strip().lower()

def parse_verified(verified_str):
    """Parse verified field"""
    if pd.isna(verified_str) or verified_str == '':
        return None
    verified_str = str(verified_str).strip().lower()
    if verified_str in ['y', 'yes']:
        return 'Y'
    elif verified_str in ['n', 'no']:
        return 'N'
    else:
        return verified_str.upper() if verified_str else None

def parse_projects_completed(projects_str):
    """Parse projects completed"""
    if pd.isna(projects_str) or projects_str == '':
        return None
    try:
        return int(float(str(projects_str).strip()))
    except ValueError:
        return None

def find_existing_person(cursor, email=None, phone=None, name=None, city=None):
    """Find if a person already exists in the database"""
    # Try email first (most reliable)
    if email:
        cursor.execute("SELECT id FROM persons WHERE email = ?", (email,))
        result = cursor.fetchone()
        if result:
            return result[0]
    
    # Try phone
    if phone:
        cursor.execute("SELECT id FROM persons WHERE phone = ?", (phone,))
        result = cursor.fetchone()
        if result:
            return result[0]
    
    # Try name + city combination (less reliable but useful)
    if name and city:
        cursor.execute("""
            SELECT id FROM persons 
            WHERE full_name = ? AND city = ?
        """, (name, city))
        result = cursor.fetchone()
        if result:
            return result[0]
    
    return None

def insert_or_update_person(cursor, person_data, source_name):
    """Insert a new person or update existing one"""
    # Normalize the data
    email = normalize_email(person_data.get('email')) if 'email' in person_data else None
    phone = normalize_phone(person_data.get('phone')) if 'phone' in person_data else None
    name = normalize_name(person_data.get('full_name')) if 'full_name' in person_data else None
    city = normalize_city(person_data.get('city')) if 'city' in person_data else None
    
    # Check if person already exists
    existing_id = find_existing_person(cursor, email, phone, name, city)
    
    if existing_id:
        # Update existing record
        update_fields = []
        update_values = []
        
        # Only update fields that are not None/empty
        for field, value in person_data.items():
            if value is not None and value != '':
                if field == 'email':
                    update_fields.append("email = ?")
                    update_values.append(normalize_email(value))
                elif field == 'phone':
                    update_fields.append("phone = ?")
                    update_values.append(normalize_phone(value))
                elif field == 'full_name':
                    update_fields.append("full_name = ?")
                    update_values.append(normalize_name(value))
                elif field == 'city':
                    update_fields.append("city = ?")
                    update_values.append(normalize_city(value))
                else:
                    update_fields.append(f"{field} = ?")
                    update_values.append(value)
        
        # Update source_sources to include this source
        cursor.execute("SELECT source_sources FROM persons WHERE id = ?", (existing_id,))
        current_sources = cursor.fetchone()[0] or ""
        sources_list = [s.strip() for s in current_sources.split(',') if s.strip()]
        if source_name not in sources_list:
            sources_list.append(source_name)
        update_fields.append("source_sources = ?")
        update_values.append(','.join(sources_list))
        update_values.append(existing_id)  # For WHERE clause
        
        if update_fields:
            update_query = f"UPDATE persons SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
            cursor.execute(update_query, update_values)
        
        return existing_id
    else:
        # Insert new record
        person_data['email'] = normalize_email(person_data.get('email')) if 'email' in person_data else None
        person_data['phone'] = normalize_phone(person_data.get('phone')) if 'phone' in person_data else None
        person_data['full_name'] = normalize_name(person_data.get('full_name')) if 'full_name' in person_data else None
        person_data['city'] = normalize_city(person_data.get('city')) if 'city' in person_data else None
        person_data['source_sources'] = source_name
        person_data['created_at'] = datetime.now().isoformat()
        person_data['updated_at'] = datetime.now().isoformat()
        
        fields = ', '.join(person_data.keys())
        placeholders = ', '.join(['?' for _ in person_data])
        query = f"INSERT INTO persons ({fields}) VALUES ({placeholders})"
        
        cursor.execute(query, list(person_data.values()))
        return cursor.lastrowid

def process_source1(cursor):
    """Process Naukri Applicants CSV"""
    print("Processing Source 1: Naukri Applicants...")
    df = pd.read_csv(os.path.join("data", "source1_naukri_applicants.csv"))
    
    processed = 0
    for _, row in df.iterrows():
        person_data = {
            'full_name': str(row['Full Name']).strip() if pd.notna(row['Full Name']) else None,
            'email': str(row['Email']).strip() if pd.notna(row['Email']) else None,
            'phone': row['Phone'] if pd.notna(row['Phone']) else None,
            'city': str(row['City']).strip() if pd.notna(row['City']) else None,
            'experience_years': float(row['Experience (Years)']) if pd.notna(row['Experience (Years)']) else None,
            'current_ctc': float(row['Current CTC']) if pd.notna(row['Current CTC']) else None,
            'applied_date': parse_date(row['Applied Date']) if pd.notna(row['Applied Date']) else None,
            'skills': str(row['Skills']).strip() if pd.notna(row['Skills']) else None,
            'rate': None,  # Not in source 1
            'status': None,  # Not in source 1
            'verified': None,  # Not in source 1
            'projects_completed': None  # Not in source 1
        }
        
        person_id = insert_or_update_person(cursor, person_data, 'naukri_applicants')
        processed += 1
        
        if processed % 10 == 0:
            print(f"  Processed {processed} records...")
    
    print(f"Source 1 complete: {processed} records processed")
    return processed

def process_source2(cursor):
    """Process Gig Workers CSV"""
    print("Processing Source 2: Gig Workers...")
    df = pd.read_csv(os.path.join("data", "source2_gig_workers.csv"))
    
    processed = 0
    for _, row in df.iterrows():
        # Skip completely empty rows
        if pd.isna(row['email_id']) and pd.isna(row['worker_name']):
            continue
            
        person_data = {
            'full_name': str(row['worker_name']).strip() if pd.notna(row['worker_name']) else None,
            'email': str(row['email_id']).strip() if pd.notna(row['email_id']) else None,
            'phone': None,  # Not in source 2
            'city': str(row['location']).strip() if pd.notna(row['location']) else None,
            'experience_years': None,  # Not in source 2
            'current_ctc': None,  # Not in source 2
            'applied_date': None,  # Not in source 2
            'skills': str(row['skill_tags']).strip() if pd.notna(row['skill_tags']) else None,
            'rate': str(row['rate']).strip() if pd.notna(row['rate']) else None,
            'status': str(row['status']).strip() if pd.notna(row['status']) else None,
            'verified': None,  # Not in source 2
            'projects_completed': None  # Not in source 2
        }
        
        person_id = insert_or_update_person(cursor, person_data, 'gig_workers')
        processed += 1
        
        if processed % 10 == 0:
            print(f"  Processed {processed} records...")
    
    print(f"Source 2 complete: {processed} records processed")
    return processed

def process_source3(cursor):
    """Process CBNexus Contacts CSV"""
    print("Processing Source 3: CBNexus Contacts...")
    df = pd.read_csv(os.path.join("data", "source3_cbnexus_contacts.csv"))
    
    processed = 0
    for _, row in df.iterrows():
        person_data = {
            'full_name': str(row['Name']).strip() if pd.notna(row['Name']) else None,
            'email': None,  # Not in source 3
            'phone': str(row['Phone Number']).strip() if pd.notna(row['Phone Number']) else None,
            'city': str(row['City']).strip() if pd.notna(row['City']) else None,
            'experience_years': None,  # Not in source 3
            'current_ctc': None,  # Not in source 3
            'applied_date': None,  # Not in source 3
            'skills': None,  # Not in source 3
            'rate': None,  # Not in source 3
            'status': None,  # Not in source 3
            'verified': str(row['Verified']).strip() if pd.notna(row['Verified']) else None,
            'projects_completed': int(row['Projects Completed']) if pd.notna(row['Projects Completed']) and str(row['Projects Completed']).strip().isdigit() else None
        }
        
        person_id = insert_or_update_person(cursor, person_data, 'cbnexus_contacts')
        processed += 1
        
        if processed % 10 == 0:
            print(f"  Processed {processed} records...")
    
    print(f"Source 3 complete: {processed} records processed")
    return processed

def main():
    """Main merge function"""
    print("Starting data merge process...")
    
    # Connect to database
    conn = sqlite3.connect('consultbae.db')
    cursor = conn.cursor()
    
    try:
        # Process each source
        count1 = process_source1(cursor)
        count2 = process_source2(cursor)
        count3 = process_source3(cursor)
        
        # Commit changes
        conn.commit()
        
        # Show final statistics
        cursor.execute("SELECT COUNT(*) FROM persons")
        total_persons = cursor.fetchone()[0]
        
        print("\n" + "="*50)
        print("MERGE COMPLETE")
        print("="*50)
        print(f"Source 1 records processed: {count1}")
        print(f"Source 2 records processed: {count2}")
        print(f"Source 3 records processed: {count3}")
        print(f"Total unique persons in database: {total_persons}")
        print(f"Duplicates eliminated: {count1 + count2 + count3 - total_persons}")
        
        # Show sample of merged data
        print("\nSample merged records:")
        cursor.execute("""
            SELECT id, full_name, email, phone, city, source_sources 
            FROM persons 
            LIMIT 5
        """)
        samples = cursor.fetchall()
        for sample in samples:
            print(f"  ID: {sample[0]}, Name: {sample[1]}, Email: {sample[2]}, Phone: {sample[3]}, City: {sample[4]}, Sources: {sample[5]}")
            
    except Exception as e:
        print(f"Error during merge: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    main()