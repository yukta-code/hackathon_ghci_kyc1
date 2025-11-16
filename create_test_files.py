#!/usr/bin/env python3
"""
Generate dummy test PDFs for KYC verification
These will have good quality to pass verification checks
"""

from PIL import Image, ImageDraw, ImageFont
import os

# Create test_files directory
os.makedirs('test_files', exist_ok=True)

# Create a realistic ID document (1600x1000 - high quality)
def create_document():
    img = Image.new('RGB', (1600, 1000), color=(245, 245, 250))
    draw = ImageDraw.Draw(img)
    
    # Title
    draw.rectangle([50, 50, 1550, 150], fill=(70, 130, 180))
    draw.text((800, 100), "GOVERNMENT ID", fill=(255, 255, 255), anchor="mm", font=None)
    
    # Photo placeholder
    draw.rectangle([100, 200, 500, 700], fill=(200, 200, 200))
    draw.text((300, 450), "Photo", fill=(100, 100, 100), anchor="mm", font=None)
    
    # Details section
    details = [
        ("Name:", "JOHN DOE"),
        ("ID Number:", "1234 5678 9012"),
        ("Date of Birth:", "01/01/1990"),
        ("Address:", "123 Main Street, City"),
        ("Issue Date:", "01/01/2020"),
        ("Expiry Date:", "01/01/2030"),
    ]
    
    y = 250
    for label, value in details:
        draw.text((600, y), label, fill=(80, 80, 80), font=None)
        draw.text((800, y), value, fill=(0, 0, 0), font=None)
        y += 70
    
    # Border
    draw.rectangle([10, 10, 1590, 990], outline=(70, 130, 180), width=5)
    
    # Convert to RGB and save as PDF
    img_rgb = img.convert('RGB')
    img_rgb.save('test_files/document_aadhaar.pdf', 'PDF', resolution=100.0)
    print("✓ Created: test_files/document_aadhaar.pdf (1600x1000)")

# Create a realistic passport (1400x2000 - high quality)
def create_passport():
    img = Image.new('RGB', (1400, 2000), color=(230, 180, 150))
    draw = ImageDraw.Draw(img)
    
    # Header
    draw.rectangle([50, 50, 1350, 200], fill=(139, 0, 0))
    draw.text((700, 125), "PASSPORT", fill=(255, 215, 0), anchor="mm", font=None)
    
    # Photo
    draw.rectangle([100, 300, 600, 900], fill=(200, 200, 200))
    draw.text((350, 600), "Photo", fill=(100, 100, 100), anchor="mm", font=None)
    
    # Details
    details = [
        ("Surname:", "DOE"),
        ("Given Names:", "JOHN"),
        ("Nationality:", "COUNTRY"),
        ("Date of Birth:", "01 JAN 1990"),
        ("Place of Birth:", "CITY, COUNTRY"),
        ("Sex:", "M"),
        ("Passport No:", "P12345678"),
        ("Issue Date:", "01 JAN 2020"),
        ("Expiry Date:", "01 JAN 2030"),
    ]
    
    y = 350
    for label, value in details:
        draw.text((700, y), label, fill=(80, 80, 80), font=None)
        draw.text((900, y), value, fill=(0, 0, 0), font=None)
        y += 70
    
    # MRZ zone (Machine Readable Zone)
    draw.rectangle([50, 1700, 1350, 1900], fill=(50, 50, 50))
    draw.text((700, 1750), "P<COUNTRY<<DOE<<JOHN<<<<<<<<<<<<<<<<<<<<<<<<", 
              fill=(255, 255, 255), anchor="mm", font=None)
    draw.text((700, 1850), "P123456789COUNTRY9001010M3001015<<<<<<<<<<<6",
              fill=(255, 255, 255), anchor="mm", font=None)
    
    # Border
    draw.rectangle([10, 10, 1390, 1990], outline=(139, 0, 0), width=5)
    
    # Convert to RGB and save as PDF
    img_rgb = img.convert('RGB')
    img_rgb.save('test_files/document_passport.pdf', 'PDF', resolution=100.0)
    print("✓ Created: test_files/document_passport.pdf (1400x2000)")

# Create a realistic selfie (1920x1080 - high quality)
def create_selfie():
    img = Image.new('RGB', (1920, 1080), color=(240, 230, 220))
    draw = ImageDraw.Draw(img)
    
    # Face oval
    draw.ellipse([660, 240, 1260, 840], fill=(255, 220, 200), outline=(180, 140, 120), width=3)
    
    # Eyes
    draw.ellipse([810, 420, 870, 480], fill=(100, 100, 100))
    draw.ellipse([1050, 420, 1110, 480], fill=(100, 100, 100))
    
    # Nose
    draw.polygon([(960, 480), (940, 580), (980, 580)], fill=(220, 180, 160))
    
    # Mouth
    draw.arc([860, 620, 1060, 720], 0, 180, fill=(180, 100, 100), width=4)
    
    # Hair
    draw.ellipse([660, 240, 1260, 540], fill=(80, 50, 30), outline=(80, 50, 30))
    
    # Text watermark
    draw.text((960, 100), "Selfie - Live Capture", fill=(150, 150, 150), anchor="mm", font=None)
    
    # Save as JPEG (selfies are typically photos, not PDFs)
    img.save('test_files/selfie_photo.jpg', 'JPEG', quality=95)
    print("✓ Created: test_files/selfie_photo.jpg (1920x1080)")

# Create driver's license (1500x950 - high quality)
def create_drivers_license():
    img = Image.new('RGB', (1500, 950), color=(255, 250, 240))
    draw = ImageDraw.Draw(img)
    
    # Header
    draw.rectangle([50, 50, 1450, 150], fill=(0, 100, 180))
    draw.text((750, 100), "DRIVER LICENSE", fill=(255, 255, 255), anchor="mm", font=None)
    
    # Photo
    draw.rectangle([100, 200, 450, 650], fill=(200, 200, 200))
    draw.text((275, 425), "Photo", fill=(100, 100, 100), anchor="mm", font=None)
    
    # Details
    details = [
        ("Name:", "JOHN DOE"),
        ("License No:", "DL-123456789"),
        ("DOB:", "01/01/1990"),
        ("Address:", "123 Main St, City, State 12345"),
        ("Class:", "A"),
        ("Issue:", "01/01/2020"),
        ("Exp:", "01/01/2028"),
        ("Restrictions:", "NONE"),
    ]
    
    y = 250
    for label, value in details:
        draw.text((550, y), label, fill=(80, 80, 80), font=None)
        draw.text((750, y), value, fill=(0, 0, 0), font=None)
        y += 65
    
    # Border
    draw.rectangle([10, 10, 1490, 940], outline=(0, 100, 180), width=5)
    
    # Convert to RGB and save as PDF
    img_rgb = img.convert('RGB')
    img_rgb.save('test_files/document_drivers_license.pdf', 'PDF', resolution=100.0)
    print("✓ Created: test_files/document_drivers_license.pdf (1500x950)")

if __name__ == '__main__':
    print("\n🎨 Creating test KYC PDFs...\n")
    create_document()
    create_passport()
    create_drivers_license()
    create_selfie()
    print("\n✅ All test files created successfully!")
    print("\nTest files created in: test_files/")
    print("- document_aadhaar.pdf (Aadhaar card)")
    print("- document_passport.pdf (Passport)")
    print("- document_drivers_license.pdf (Driver's License)")
    print("- selfie_photo.jpg (Selfie)")
    print("\nYou can upload any document (PDF) + selfie (JPG) combination to test the system.")
    print("These high-quality files should pass verification checks! 🚀\n")
