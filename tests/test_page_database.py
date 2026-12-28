"""Exercise the Gramlot page database boundary across two independent calls."""
import asyncio
from types import SimpleNamespace

from asqueel import SqlDatabaseConfig
from gramlot.page import Page
from kajenn_db.asqueel import AsqueelDbHandler


async def test_page_database(tmp_path):
    source = SqlDatabaseConfig()
    root = source.source.db("notes", implementation="sqlite")
    root.connection("main", database=str(tmp_path / "notes.sqlite"))
    table = root.packages().package("app", sqlschema="main", sqlprefix=False).table(
        "note", pkey="id", caption_field="text")
    table.column("id")
    table.column("text")
    server = SimpleNamespace(databases={}, run_sync=asyncio.to_thread)
    handler = server.databases["main"] = AsqueelDbHandler(server)
    handler.add_database("main", {"source": source})
    try:
        handler.migrate("main")
        for writing in (True, False):
            call = SimpleNamespace(databases={})
            native = call.databases["main"] = handler.take("main", call)
            try:
                page = Page()
                page.application = SimpleNamespace(db=handler.page_db(native))
                if writing:
                    page.db.native.table("app.note").sql_insert([{"id": "1", "text": "Ciao"}])
                    page.db.native.commit()
                query = page.db.query("app.note", ["text"], [], ["id"], 1)
                assert query.fetch() == [{"text": "Ciao"}]
            finally:
                handler.release(call)
    finally:
        await handler.close()
