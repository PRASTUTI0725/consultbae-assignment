# ConsultBae Audio Collection App
# Streamlit app for audio recording/upload with metadata extraction

import streamlit as st
import sqlite3
import os
from datetime import datetime
import tempfile
import librosa
import numpy as np
from pydub import AudioSegment

# Database setup
DB_PATH = "consultbae.db"

def init_db():
    """Initialize database connection and ensure tables exist with correct schema"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Drop audio_submissions table if it exists to ensure correct schema
    # This fixes issues with incorrect column types (e.g., loudness_db as BLOB instead of REAL)
    cursor.execute("DROP TABLE IF EXISTS audio_submissions")
    
    # Create audio_submissions table with correct schema
    cursor.execute('''
        CREATE TABLE audio_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            name TEXT NOT NULL,
            phone_number TEXT,
            audio_file_path TEXT,
            duration REAL,
            sample_rate INTEGER,
            bitrate INTEGER,
            loudness_db REAL,
            noise_estimate TEXT,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (person_id) REFERENCES persons (id)
        )
    ''')
    conn.commit()
    conn.close()

def get_person_by_name_phone(name, phone):
    """Find person in database by name and phone (case-insensitive, partial match)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, full_name, email, phone 
        FROM persons 
        WHERE full_name LIKE ? AND phone LIKE ?
    ''', (f'%{name}%', f'%{phone}%'))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {
            'id': result[0],
            'full_name': result[1],
            'email': result[2],
            'phone': result[3]
        }
    return None

def save_audio_submission(person_id, name, phone, audio_path, duration, sample_rate, bitrate, loudness_db, noise_estimate):
    """Save audio submission to database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Ensure loudness_db is a float (in case it's passed as something else)
    if loudness_db is not None:
        loudness_db = float(loudness_db)
    
    cursor.execute('''
        INSERT INTO audio_submissions 
        (person_id, name, phone_number, audio_file_path, duration, sample_rate, bitrate, loudness_db, noise_estimate)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (person_id, name, phone, audio_path, duration, sample_rate, bitrate, loudness_db, noise_estimate))
    
    conn.commit()
    conn.close()

def extract_audio_metadata(audio_file_path):
    """Extract duration, sample rate, bitrate, and loudness from audio file"""
    try:
        # Load audio file
        y, sr = librosa.load(audio_file_path, sr=None)
        
        # Duration in seconds
        duration = librosa.get_duration(y=y, sr=sr)
        
        # Sample rate in Hz
        sample_rate = sr
        
        # Bitrate estimation (simplified)
        # Get file size and calculate approximate bitrate in bits per second
        file_size = os.path.getsize(audio_file_path)
        bitrate = int((file_size * 8) / duration) if duration > 0 else 0  # bits per second
        
        # Loudness (RMS energy in dB)
        rms = np.sqrt(np.mean(y**2))
        loudness_db = 20 * np.log10(rms) if rms > 0 else -np.inf
        
        # Noise estimate (simplified: ratio of high-frequency energy to total energy)
        # Convert to frequency domain
        S = np.abs(librosa.stft(y))
        # High frequency energy (upper 25% of spectrum)
        high_freq_energy = np.sum(S[int(0.75*S.shape[0]):, :])
        total_energy = np.sum(S)
        noise_ratio = high_freq_energy / total_energy if total_energy > 0 else 0
        noise_estimate = f"{noise_ratio:.2f} (0-1 scale, lower=cleaner)"
        
        return {
            'duration': round(duration, 2),
            'sample_rate': sample_rate,
            'bitrate': bitrate,
            'loudness_db': round(loudness_db, 2),
            'noise_estimate': noise_estimate
        }
    except Exception as e:
        st.error(f"Error extracting audio metadata: {str(e)}")
        return None

def main():
    st.set_page_config(
        page_title="ConsultBae Audio Collection App",
        page_icon=None,
        layout="centered"
    )
    
    st.title("ConsultBae Audio Collection App")
    st.markdown("---")
    
    # Initialize database
    init_db()
    
    # Form for user input
    with st.form("audio_submission_form"):
        st.subheader("Submit Audio Recording")
        
        # Personal information
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Full Name *", placeholder="Enter your full name")
        with col2:
            phone = st.text_input("Phone Number *", placeholder="Enter your phone number")
        
        # Audio input options
        st.subheader("Audio Input")
        input_method = st.radio(
            "Choose input method:",
            ["Record audio", "Upload audio file"],
            horizontal=True
        )
        
        audio_data = None
        if input_method == "Record audio":
            audio_data = st.audio_input("Record your audio")
        else:
            audio_file = st.file_uploader(
                "Upload audio file",
                type=['wav', 'mp3', 'ogg', 'm4a'],
                help="Supported formats: WAV, MP3, OGG, M4A"
            )
            if audio_file is not None:
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{audio_file.name.split('.')[-1]}") as tmp_file:
                    tmp_file.write(audio_file.getbuffer())
                    audio_data = tmp_file.name
        
        # Submit button
        submitted = st.form_submit_button("Submit Audio", type="primary")
        
        if submitted:
            # Validation
            if not name or not phone:
                st.error("Please fill in both name and phone number")
                return
            
            if audio_data is None:
                st.error("Please record or upload an audio file")
                return
            
            # Find person in database
            person = get_person_by_name_phone(name, phone)
            
            if person:
                st.info(f"Found existing record: {person['full_name']} (ID: {person['id']})")
                person_id = person['id']
            else:
                st.warning("No existing record found. Creating new person entry...")
                # Create new person record
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO persons (full_name, phone, source_sources)
                    VALUES (?, ?, ?)
                ''', (name, phone, 'audio_app'))
                person_id = cursor.lastrowid
                conn.commit()
                conn.close()
                st.success(f"Created new person record with ID: {person_id}")
            
            # Process audio file
            if isinstance(audio_data, str):  # File path from upload
                audio_path = audio_data
                temp_file_to_clean = audio_path
            else:  # Audio data from recorder
                # Save audio data to temporary file
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                    tmp_file.write(audio_data.getvalue())
                    audio_path = tmp_file.name
                    temp_file_to_clean = audio_path
            
            # Extract metadata
            with st.spinner("Analyzing audio..."):
                metadata = extract_audio_metadata(audio_path)
            
            if metadata:
                # Save to database
                save_audio_submission(
                    person_id=person_id,
                    name=name,
                    phone=phone,
                    audio_path=audio_path,
                    duration=metadata['duration'],
                    sample_rate=metadata['sample_rate'],
                    bitrate=metadata['bitrate'],
                    loudness_db=metadata['loudness_db'],
                    noise_estimate=metadata['noise_estimate']
                )
                
                st.success("Audio submitted successfully!")
                
                # Display metadata
                st.subheader("Audio Metadata")
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Duration", f"{metadata['duration']} seconds")
                    st.metric("Sample Rate", f"{metadata['sample_rate']} Hz")
                with col2:
                    st.metric("Bitrate", f"{metadata['bitrate']} bps")
                    st.metric("Loudness", f"{metadata['loudness_db']} dB")
                
                st.info(f"Noise Estimate: {metadata['noise_estimate']}")
                
                # Clean up temp file if it was created
                if temp_file_to_clean and os.path.exists(temp_file_to_clean):
                    try:
                        os.unlink(temp_file_to_clean)
                    except:
                        pass
            else:
                st.error("Failed to process audio file")
    
    # Display recent submissions
    st.markdown("---")
    st.subheader("Recent Submissions")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            s.id,
            s.name,
            s.phone_number,
            s.duration,
            s.sample_rate,
            s.bitrate,
            s.loudness_db,
            s.noise_estimate,
            s.submitted_at
        FROM audio_submissions s
        ORDER BY s.submitted_at DESC
        LIMIT 10
    ''')
    
    submissions = cursor.fetchall()
    conn.close()
    
    if submissions:
        for sub in submissions:
            # Handle the submitted_at field properly - it might be a string or datetime
            submitted_at = sub[8]
            if isinstance(submitted_at, str):
                # If it's already a string, use it directly
                time_str = submitted_at
            else:
                # If it's a datetime object, format it
                time_str = submitted_at.strftime('%Y-%m-%d %H:%M')
            
            # Format loudness for display
            loudness_display = f"{sub[6]:.2f} dB" if isinstance(sub[6], (int, float)) else str(sub[6])
            
            with st.expander(f"Submission #{sub[0]} - {sub[1]} ({time_str})"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Name:** {sub[1]}")
                    st.write(f"**Phone:** {sub[2]}")
                    st.write(f"**Duration:** {sub[3]} seconds")
                    st.write(f"**Sample Rate:** {sub[4]} Hz")
                with col2:
                    st.write(f"**Bitrate:** {sub[5]} bps")
                    st.write(f"**Loudness:** {loudness_display}")
                    st.write(f"**Noise:** {sub[7]}")
                    st.write(f"**Submitted:** {time_str}")
    else:
        st.info("No audio submissions yet. Be the first to submit!")

if __name__ == "__main__":
    main()