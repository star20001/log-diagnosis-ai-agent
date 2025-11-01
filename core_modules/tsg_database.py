# tsg_database.py
import os
import threading
from typing import Dict, Optional
from tsg_parser import TSGParser

class TSGDatabase:
    """线程安全的TSG数据库:加载并缓存TSG文件"""
    def __init__(self, tsg_dir: str = "my/TSG/"):
        self.tsg_dir = tsg_dir
        self.tsg_db: Dict[str, Dict] = {}  # {TSG文件名: 结构化信息}
        self.parser = TSGParser()
        self.root_tsg_id = "rootTSG.md"
        # 线程锁:保证TSG缓存操作的原子性
        self.tsg_lock = threading.Lock()

    def is_root_tsg(self, tsg_id: str) -> bool:
        return tsg_id.lower() == self.root_tsg_id.lower()

    def load_root_tsg(self) -> Dict:
        """加载根节点TSG(线程安全)"""
        root_path = os.path.join(self.tsg_dir, self.root_tsg_id)
        if not os.path.exists(root_path):
            raise FileNotFoundError(f"Root TSG not found: {root_path}")
        
        with self.tsg_lock:
            if self.root_tsg_id in self.tsg_db:
                return self.tsg_db[self.root_tsg_id]
            
            with open(root_path, "r", encoding="utf-8") as f:
                content = f.read()
            root_tsg = self.parser.parse(content, self.root_tsg_id)
            self.tsg_db[self.root_tsg_id] = root_tsg
            print(f"Loaded root TSG: {self.root_tsg_id} (thread-safe)")
            return root_tsg

    def get_tsg(self, tsg_id: str) -> Optional[Dict]:
        """加载指定TSG(线程安全)"""
        # 1. 先查缓存,命中则返回
        with self.tsg_lock:
            if tsg_id in self.tsg_db:
                return self.tsg_db[tsg_id]
        
        # 2. 缓存未命中,从文件加载
        tsg_path = os.path.join(self.tsg_dir, tsg_id)
        if not os.path.exists(tsg_path):
            print(f"TSG file not found: {tsg_path}")
            return None
        
        try:
            with open(tsg_path, "r", encoding="utf-8") as f:
                content = f.read()
            tsg_info = self.parser.parse(content, tsg_id)
            
            # 3. 写入缓存(线程安全)
            with self.tsg_lock:
                self.tsg_db[tsg_id] = tsg_info
            print(f"Loaded TSG: {tsg_id} (thread-safe)")
            return tsg_info
        except Exception as e:
            print(f"Failed to load TSG {tsg_id}: {str(e)}")
            return None