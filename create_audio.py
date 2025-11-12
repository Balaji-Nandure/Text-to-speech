# # Basic usage (default 1.25x speed)
# python create_audio.py "FOML Chapters/ch30.md"

# # Specify output file
# python create_audio.py "FOML Chapters/ch31.md" -o "my_audio.mp3"

# # Custom speed (1.5x = 50% faster)
# python create_audio.py "FOML Chapters/ch31.md" --speed 1.5

# # All options together
# python create_audio.py "path/to/book.md" -o "output.mp3" --speed 1.25


"""
Generic Markdown/PDF to Audio Converter
Converts markdown or PDF files to audio using Indian female voice with customizable speed.
For PDF files: extracts text to markdown first, then converts to audio.

USAGE EXAMPLES:
==============

Basic usage (default speed 1.25x):
    python create_audio.py "FOML Chapters/ch30.md"
    python create_audio.py "document.pdf"

Specify output file:
    python create_audio.py "FOML Chapters/ch30.md" -o "ch30_audio.mp3"
    python create_audio.py "document.pdf" -o "output.mp3"

Custom speed (1.0x = normal, 1.25x = 25% faster, 1.5x = 50% faster):
    python create_audio.py "FOML Chapters/ch31.md" --speed 1.5
    python create_audio.py "document.pdf" --speed 1.5

All options together:
    python create_audio.py "path/to/book.md" -o "output.mp3" --speed 1.25
    python create_audio.py "path/to/document.pdf" -o "output.mp3" --speed 1.25

Speed examples:
    --speed 0.75  (75% speed - slower)
    --speed 1.0   (100% speed - normal)
    --speed 1.25  (125% speed - 25% faster, default)
    --speed 1.5   (150% speed - 50% faster)
    --speed 2.0   (200% speed - 2x faster)

PDF Processing:
    When a PDF file is provided, the script will:
    1. Extract all text from the PDF
    2. Save it as a .md file (same name as PDF, with .md extension)
    3. Convert the .md file to audio

SUPPORTED FORMATS:
==================
    • Markdown files: .md, .markdown, .txt
    • PDF files: .pdf (requires PyPDF2)

REQUIREMENTS:
=============
    pip install edge-tts PyPDF2
"""

import re
import asyncio
import edge_tts
import argparse
import subprocess
import sys
from pathlib import Path

# Try to import PyPDF2, install it automatically if not found
try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    print("PyPDF2 not found. Installing automatically...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyPDF2", "--quiet"])
        import PyPDF2
        PDF_SUPPORT = True
        print("PyPDF2 installed successfully!")
    except Exception as e:
        print(f"Error installing PyPDF2: {e}")
        print("Please install manually with: pip install PyPDF2")
        PDF_SUPPORT = False


def extract_pdf_to_markdown(pdf_path, output_md_path=None):
    """
    Extract text from PDF file and save it as a markdown file.
    
    Args:
        pdf_path: Path to input PDF file
        output_md_path: Path to output markdown file (optional, auto-generated if not provided)
    
    Returns:
        Path to the created markdown file, or None if extraction failed
    """
    if not PDF_SUPPORT:
        print("Error: PDF support requires PyPDF2. Automatic installation failed.")
        print("Please install manually with: pip install PyPDF2")
        return None
    
    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        print(f"Error: PDF file '{pdf_path}' not found!")
        return None
    
    # Generate output markdown filename if not provided
    if output_md_path is None:
        output_md_path = pdf_file.with_suffix('.md')
    else:
        output_md_path = Path(output_md_path)
    
    print(f"Extracting text from PDF: {pdf_file}")
    print(f"Output markdown file: {output_md_path}")
    
    text_content = ""
    try:
        with open(pdf_file, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)
            print(f"PDF has {num_pages} pages. Extracting text...")
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                page_text = page.extract_text()
                text_content += page_text + "\n\n"
                if page_num % 10 == 0:
                    print(f"  Processed {page_num}/{num_pages} pages...")
            
            print(f"Extracted text from all {num_pages} pages.")
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None
    
    if not text_content.strip():
        print("Error: No text could be extracted from PDF!")
        return None
    
    # Clean up the extracted text
    # Remove excessive whitespace
    text_content = re.sub(r'\n\s*\n\s*\n+', '\n\n', text_content)
    text_content = re.sub(r'  +', ' ', text_content)
    # Remove control characters
    text_content = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '', text_content)
    text_content = text_content.strip()
    
    # Save to markdown file
    try:
        with open(output_md_path, 'w', encoding='utf-8') as f:
            f.write(text_content)
        print(f"[SUCCESS] Text extracted and saved to: {output_md_path.absolute()}")
        print(f"  Extracted {len(text_content)} characters")
        return output_md_path
    except Exception as e:
        print(f"Error saving markdown file: {e}")
        return None


def clean_markdown_text(text):
    """Remove markdown formatting and clean up text for TTS"""
    # Remove code blocks
    text = re.sub(r'```[\s\S]*?```', '[code block]', text)
    # Remove inline code
    text = re.sub(r'`([^`]+)`', r'\1', text)
    # Remove markdown headers
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # Remove bold/italic
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    # Remove horizontal rules
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    # Remove table formatting
    text = re.sub(r'\|', '', text)
    # Remove extra whitespace
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    # Clean up spacing
    text = re.sub(r'  +', ' ', text)
    return text.strip()


def speed_to_rate(speed):
    """
    Convert speed multiplier to edge-tts rate format.
    
    Args:
        speed: Float, e.g., 1.25 for 1.25x speed
    
    Returns:
        String rate format, e.g., "+25%" for 1.25x
    """
    if speed <= 0:
        raise ValueError("Speed must be positive")
    
    # edge-tts rate is in percentage: +25% means 25% faster (1.25x)
    # Formula: rate_percent = (speed - 1) * 100
    rate_percent = (speed - 1) * 100
    
    if rate_percent >= 0:
        return f"+{rate_percent:.0f}%"
    else:
        return f"{rate_percent:.0f}%"


async def generate_audio(input_file, output_file=None, speed=1.25):
    """
    Generate audio from markdown or PDF file with Indian female voice.
    If input is PDF, extracts text to markdown first, then converts to audio.
    
    Args:
        input_file: Path to input markdown or PDF file
        output_file: Path to output audio file (optional, auto-generated if not provided)
        speed: Speed multiplier (1.0 = normal, 1.25 = 25% faster, etc.)
    """
    # Validate input file
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: Input file '{input_file}' not found!")
        return False
    
    file_ext = input_path.suffix.lower()
    
    # Handle PDF files: extract to markdown first
    if file_ext == '.pdf':
        print("=" * 50)
        print("PDF file detected. Extracting text to markdown...")
        print("=" * 50)
        
        # Extract PDF to markdown
        md_file = extract_pdf_to_markdown(input_path)
        if md_file is None:
            print("Error: Failed to extract text from PDF!")
            return False
        
        print("=" * 50)
        print("PDF extraction complete. Proceeding with audio conversion...")
        print("=" * 50)
    elif file_ext in ['.md', '.markdown', '.txt']:
        md_file = input_path
    else:
        print(f"Warning: File '{input_file}' doesn't have a supported extension (.md, .markdown, .txt, .pdf)")
        md_file = input_path
    
    # Generate output filename if not provided
    if output_file is None:
        output_file = md_file.with_suffix('.mp3')
    else:
        output_file = Path(output_file)
    
    # Read the markdown file
    print(f"Reading markdown file: {md_file}")
    try:
        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading file: {e}")
        return False
    
    if not content.strip():
        print("Error: Input file is empty!")
        return False
    
    # Clean the text
    print("Cleaning markdown formatting...")
    clean_text = clean_markdown_text(content)
    
    if not clean_text.strip():
        print("Error: No text content found after cleaning!")
        return False
    
    # List available voices to find Indian female voice
    print("Searching for Indian female voice...")
    voices = await edge_tts.list_voices()
    
    # Look for Indian English female voices (prefer en-IN over hi-IN for English content)
    indian_voices = [v for v in voices if 'en-IN' in v['Locale'] and v['Gender'] == 'Female']
    
    if not indian_voices:
        # Fallback: try Hindi Indian female voices
        indian_voices = [v for v in voices if 'hi-IN' in v['Locale'] and v['Gender'] == 'Female']
    
    if not indian_voices:
        # Fallback: try any Indian voice with 'India' in locale
        indian_voices = [v for v in voices if 'India' in v['Locale'] and v['Gender'] == 'Female']
    
    if not indian_voices:
        # If still no Indian voices, use a generic English female voice
        print("Indian voice not found, using English female voice...")
        indian_voices = [v for v in voices if 'en' in v['Locale'].lower() and v['Gender'] == 'Female']
    
    if not indian_voices:
        print("No suitable voice found!")
        return False
    
    # Prefer AartiNeural or NeerjaNeural for Indian English
    preferred_voices = ['en-IN-AartiNeural', 'en-IN-NeerjaNeural', 'en-IN-AashiNeural', 'en-IN-AnanyaNeural']
    voice = None
    for pref in preferred_voices:
        for v in indian_voices:
            if v['ShortName'] == pref:
                voice = v
                break
        if voice:
            break
    
    if not voice:
        voice = indian_voices[0]
    
    print(f"Using voice: {voice['ShortName']} ({voice['Locale']})")
    
    # Convert speed to rate format
    rate = speed_to_rate(speed)
    print(f"Audio speed: {speed}x ({rate})")
    
    # Split text into chunks for progress tracking
    chunks = [chunk.strip() for chunk in clean_text.split('\n\n') if chunk.strip()]
    
    print(f"Generating audio file: {output_file}")
    print(f"Total content length: {len(clean_text)} characters")
    print(f"Total paragraphs: {len(chunks)}")
    print("This may take several minutes for large files...")
    print("-" * 50)
    
    try:
        # Generate audio with specified speed
        communicate = edge_tts.Communicate(clean_text, voice['ShortName'], rate=rate)
        
        await communicate.save(str(output_file))
        
        print("-" * 50)
        print(f"[SUCCESS] Audio file created successfully!")
        print(f"  Output: {output_file.absolute()}")
        print(f"  Speed: {speed}x")
        print(f"  Voice: {voice['ShortName']}")
        
        # Show file size
        file_size_mb = output_file.stat().st_size / (1024 * 1024)
        print(f"  File size: {file_size_mb:.2f} MB")
        
        return True
        
    except Exception as e:
        print(f"Error generating audio: {e}")
        return False


def main():
    """Main function to handle command-line arguments"""
    parser = argparse.ArgumentParser(
        description='Convert markdown or PDF files to audio with Indian female voice',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python create_audio.py "book.md"
  python create_audio.py "document.pdf"
  python create_audio.py "book.md" -o "output.mp3"
  python create_audio.py "document.pdf" -o "output.mp3"
  python create_audio.py "book.md" --speed 1.5
  python create_audio.py "document.pdf" --speed 1.5
  python create_audio.py "book.md" -o "output.mp3" --speed 1.25
        """
    )
    
    parser.add_argument(
        'input_file',
        type=str,
        help='Path to input markdown (.md, .markdown, .txt) or PDF (.pdf) file'
    )
    
    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='Path to output audio file (default: same as input with .mp3 extension)'
    )
    
    parser.add_argument(
        '--speed',
        type=float,
        default=1.25,
        help='Audio speed multiplier (default: 1.25 for 25%% faster). Examples: 0.75 (slower), 1.0 (normal), 1.25 (faster), 1.5 (50%% faster)'
    )
    
    args = parser.parse_args()
    
    # Validate speed
    if args.speed <= 0:
        print("Error: Speed must be positive!")
        return
    
    if args.speed > 3.0:
        print(f"Warning: Speed {args.speed}x is very fast. Audio may be hard to understand.")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Run the audio generation
    success = asyncio.run(generate_audio(args.input_file, args.output, args.speed))
    
    if success:
        print("\n[SUCCESS] Conversion completed successfully!")
    else:
        print("\n[ERROR] Conversion failed!")
        exit(1)


if __name__ == "__main__":
    main()
