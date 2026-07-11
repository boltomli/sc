# Book to Ambient Soundscape

Convert any book into a SuperCollider ambient soundscape based on text characteristics.

## Usage

```bash
python generate.py <book_file_path> [output.scd]
```

### Examples

```bash
# Generate from a text file
python generate.py novel.txt

# Specify output file
python generate.py novel.txt my_ambient.scd
```

## How It Works

The script analyzes your book's text and maps its characteristics to sound parameters:

| Text Feature | Musical Mapping |
|--------------|-----------------|
| Word length | Base frequency (longer words = higher pitch) |
| Sentence length | Rhythm speed |
| Punctuation density | Texture density |
| Paragraph count | Reverb time |
| Word count | Filter cutoff |

## Output

Generates a `.scd` file containing SuperCollider code that creates:
- A base drone pad
- An evolving texture pad  
- Granular textural elements
- Ambient background noise

## Running in SuperCollider

1. Open SuperCollider IDE
2. File → Open → select the generated `.scd` file
3. Select all code (Ctrl+A)
4. Evaluate (Ctrl+Enter)
5. Press Ctrl+. to stop

## Requirements

- Python 3.6+
- SuperCollider (to run the generated code)
