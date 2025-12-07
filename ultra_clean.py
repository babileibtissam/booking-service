# ultra_clean.py
import os
import re

def ultra_clean_file(filename):
    """Ultra cleaning of invisible characters"""
    with open(filename, 'rb') as f:
        content_bytes = f.read()
    
    # Decode with error handling
    try:
        content = content_bytes.decode('utf-8')
    except:
        content = content_bytes.decode('latin-1')
    
    # Remove ALL non-ASCII characters (keep only ASCII)
    cleaned = ''.join(char for char in content if ord(char) < 128)
    
    # Also remove control characters except newline and tab
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', cleaned)
    
    # Write cleaned file
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(cleaned)
    
    print(f"✅ Ultra cleaned: {filename}")
    
    # Show before/after
    print(f"Original length: {len(content)}")
    print(f"Cleaned length: {len(cleaned)}")
    
    # Find non-ASCII in original
    non_ascii = [(i, char, ord(char)) for i, char in enumerate(content) if ord(char) > 127]
    if non_ascii:
        print("Non-ASCII characters found in original:")
        for i, char, code in non_ascii[:10]:  # Show first 10
            print(f"  Position {i}: '{char}' (U+{code:04X})")

if __name__ == '__main__':
    files = ['app.py', 'test.py', 'diagnose.py']
    for file in files:
        if os.path.exists(file):
            ultra_clean_file(file)