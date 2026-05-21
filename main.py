#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

from src.processor import MetadataExtractor


def main():
    parser = argparse.ArgumentParser(
        description='Extract table metadata from PDF documents',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a single PDF file
  python main.py --input input/database_schema.pdf
  
  # Process with resume capability
  python main.py --input input/database_schema.pdf --resume
  
  # Specify custom output directory
  python main.py --input input/database_schema.pdf --output custom_output/
  
  # Use custom config
  python main.py --input input/database_schema.pdf --config custom_config.yaml
        """
    )
    
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Path to input PDF file'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default='output',
        help='Output directory for CSV/Excel files (default: output/)'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='config/patterns.yaml',
        help='Path to configuration file (default: config/patterns.yaml)'
    )
    
    parser.add_argument(
        '--resume',
        action='store_true',
        help='Resume from last checkpoint if available'
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    if not input_path.suffix.lower() == '.pdf':
        print(f"Error: Input file must be a PDF: {args.input}")
        sys.exit(1)
    
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {args.config}")
        sys.exit(1)
    
    try:
        print("=" * 80)
        print("PDF METADATA EXTRACTOR")
        print("=" * 80)
        print(f"Input PDF: {input_path}")
        print(f"Output Dir: {args.output}")
        print(f"Config: {config_path}")
        print(f"Resume: {args.resume}")
        print("=" * 80)
        print()
        
        extractor = MetadataExtractor(
            pdf_path=str(input_path),
            output_dir=args.output,
            config_path=str(config_path)
        )
        
        result = extractor.process(resume=args.resume)
        
        print()
        print("=" * 80)
        print("EXTRACTION COMPLETE")
        print("=" * 80)
        print(f"CSV Output: {result['output_csv']}")
        if result['output_excel']:
            print(f"Excel Output: {result['output_excel']}")
        print()
        print(f"Tables Extracted: {result['stats']['tables_extracted']}")
        print(f"Total Columns: {result['stats']['total_columns']}")
        print(f"Warnings: {result['stats']['warnings']}")
        print(f"Errors: {result['stats']['errors']}")
        print("=" * 80)
        
        if result['stats']['errors'] > 0:
            print("\nNote: Some errors occurred. Check the log file for details.")
            sys.exit(1)
        
    except KeyboardInterrupt:
        print("\n\nExtraction interrupted by user.")
        print("You can resume using --resume flag")
        sys.exit(130)
    
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
