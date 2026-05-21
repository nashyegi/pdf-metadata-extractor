import json
import pickle
from pathlib import Path
from typing import Any, Dict, Optional


class CheckpointManager:
    def __init__(self, checkpoint_dir: str, pdf_name: str):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_file = self.checkpoint_dir / f"{pdf_name}_checkpoint.pkl"
        self.metadata_file = self.checkpoint_dir / f"{pdf_name}_metadata.json"
    
    def save_checkpoint(self, page_num: int, state: Dict[str, Any], extracted_tables: list):
        checkpoint_data = {
            'page_num': page_num,
            'state': state,
            'extracted_tables_count': len(extracted_tables)
        }
        
        try:
            with open(self.checkpoint_file, 'wb') as f:
                pickle.dump(checkpoint_data, f)
            
            metadata = {
                'last_page': page_num,
                'tables_extracted': len(extracted_tables),
                'timestamp': str(Path(self.checkpoint_file).stat().st_mtime)
            }
            with open(self.metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
                
        except Exception as e:
            raise Exception(f"Failed to save checkpoint: {e}")
    
    def load_checkpoint(self) -> Optional[Dict[str, Any]]:
        if not self.checkpoint_file.exists():
            return None
        
        try:
            with open(self.checkpoint_file, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            print(f"Warning: Failed to load checkpoint: {e}")
            return None
    
    def clear_checkpoint(self):
        if self.checkpoint_file.exists():
            self.checkpoint_file.unlink()
        if self.metadata_file.exists():
            self.metadata_file.unlink()
    
    def has_checkpoint(self) -> bool:
        return self.checkpoint_file.exists()
