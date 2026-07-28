from pathlib import Path
import shutil

ROOT = Path.cwd()
BUNDLE = Path(__file__).resolve().parent

for relative in [
    "src/argo/knowledge/__init__.py",
    "src/argo/knowledge/models.py",
    "src/argo/knowledge/chunker.py",
    "src/argo/knowledge/repository.py",
    "src/argo/tests/knowledge/test_models.py",
    "src/argo/tests/knowledge/test_chunker.py",
    "src/argo/tests/knowledge/test_repository.py",
]:
    source = BUNDLE / relative
    target = ROOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

path = ROOT / "src/argo/memory/database.py"
text = path.read_text()

old_initialize = """            self._create_core_tables(connection)\n            self._migrate_memories_table(connection)\n            self._create_indexes(connection)"""
new_initialize = """            self._create_core_tables(connection)\n            self._migrate_memories_table(connection)\n            self._create_knowledge_tables(connection)\n            self._create_indexes(connection)"""
if old_initialize not in text and new_initialize not in text:
    raise RuntimeError("Database.initialize() anchor not found.")
text = text.replace(old_initialize, new_initialize)

method = '''\n    def _create_knowledge_tables(\n        self,\n        connection: sqlite3.Connection,\n    ) -> None:\n        """Create knowledge items and chunks tables."""\n\n        connection.executescript(\n            """\n            CREATE TABLE IF NOT EXISTS knowledge_items (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                title TEXT NOT NULL,\n                source_type TEXT NOT NULL,\n                source_uri TEXT,\n                file_type TEXT,\n                content_hash TEXT NOT NULL UNIQUE,\n                metadata_json TEXT NOT NULL DEFAULT '{}',\n                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP\n            );\n\n            CREATE TABLE IF NOT EXISTS knowledge_chunks (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                knowledge_item_id INTEGER NOT NULL,\n                chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),\n                content TEXT NOT NULL,\n                page_number INTEGER CHECK (\n                    page_number IS NULL OR page_number >= 1\n                ),\n                token_count INTEGER NOT NULL DEFAULT 0 CHECK (token_count >= 0),\n                metadata_json TEXT NOT NULL DEFAULT '{}',\n                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n                UNIQUE (knowledge_item_id, chunk_index),\n                FOREIGN KEY (knowledge_item_id)\n                    REFERENCES knowledge_items(id)\n                    ON DELETE CASCADE\n            );\n            """\n        )\n'''
anchor = "    def _migrate_memories_table(\n"
if "def _create_knowledge_tables(" not in text:
    if anchor not in text:
        raise RuntimeError("Knowledge method insertion anchor not found.")
    text = text.replace(anchor, method + "\n" + anchor, 1)

indexes = '''\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_items_title\n            ON knowledge_items(title);\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_items_source_type\n            ON knowledge_items(source_type);\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_items_content_hash\n            ON knowledge_items(content_hash);\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_items_updated_at\n            ON knowledge_items(updated_at);\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_item\n            ON knowledge_chunks(knowledge_item_id);\n\n            CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_page\n            ON knowledge_chunks(page_number);'''
index_anchor = """            CREATE INDEX IF NOT EXISTS idx_memories_updated_at\n            ON memories(updated_at);"""
if "idx_knowledge_items_title" not in text:
    if index_anchor not in text:
        raise RuntimeError("Database index insertion anchor not found.")
    text = text.replace(index_anchor, index_anchor + indexes, 1)

path.write_text(text)
print("ARGO v0.5.1 applied successfully.")
