"""Check launcher settings without starting a server or reading real credentials."""

import os
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import uvicorn

from app.dev import main


class DevServerTests(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory(prefix="chatkit dev ")))
        backend = root / "backend"
        (backend / "app").mkdir(parents=True)
        self.enterContext(chdir(backend))
        self.enterContext(patch.dict(os.environ, clear=True))
        self.run_server = self.enterContext(patch("uvicorn.run"))

    def test_defaults_without_env_file(self):
        main()
        self.run_server.assert_called_once_with(
            "app.main:app",
            host="127.0.0.1",
            port=8000,
            reload=True,
            reload_dirs=["app"],
            env_file=None,
        )

    def test_env_file_and_shell_overrides(self):
        Path("../.env.local").write_text(
            'OPENAI_API_KEY="test # value"\nCHATKIT_MODEL=file\nCHATKIT_PORT=8888\n',
            encoding="utf-8",
        )
        os.environ.update(CHATKIT_MODEL="shell", CHATKIT_PORT="8010")
        # Let Uvicorn parse the file without binding a socket.
        self.run_server.side_effect = uvicorn.Config
        main()
        self.assertEqual(os.environ["OPENAI_API_KEY"], "test # value")
        self.assertEqual(os.environ["CHATKIT_MODEL"], "shell")
        self.assertEqual(self.run_server.call_args.kwargs["port"], 8010)

    def test_empty_port_uses_default(self):
        os.environ["CHATKIT_PORT"] = ""
        main()
        self.assertEqual(self.run_server.call_args.kwargs["port"], 8000)

    def test_invalid_port_stops_before_startup(self):
        for port in ["0", "-1", "65536", "8_000", "bad", "8000/path"]:
            with (
                self.subTest(port=port),
                self.assertRaisesRegex(SystemExit, "CHATKIT_PORT"),
            ):
                os.environ["CHATKIT_PORT"] = port
                main()
        self.run_server.assert_not_called()
