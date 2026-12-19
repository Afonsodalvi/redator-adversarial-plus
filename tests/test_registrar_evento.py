"""Testes do registro de eventos encadeado por hash."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import registrar_evento as rv  # noqa: E402


class Cadeia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / "evidence" / "log.jsonl"

    def test_encadeia_e_verifica(self):
        a = rv.registrar(self.log, "revisao_adversarial", "CASO-1", "Fulana", {"bloqueantes": 2})
        b = rv.registrar(self.log, "aprovado_para_protocolo", "CASO-1", "Fulana", {})
        self.assertEqual(a["prev_hash"], "genesis")
        self.assertEqual(b["prev_hash"], a["hash"])
        self.assertIsNone(rv.verificar(self.log))
        self.assertEqual(rv.main(["--log", str(self.log), "verificar"]), 0)

    def test_detecta_alteracao(self):
        rv.registrar(self.log, "revisao_adversarial", "CASO-1", "Fulana", {"bloqueantes": 2})
        rv.registrar(self.log, "aprovado_para_protocolo", "CASO-1", "Fulana", {})
        linhas = self.log.read_text("utf-8").splitlines()
        adulterada = json.loads(linhas[0])
        adulterada["payload"]["bloqueantes"] = 0
        self.log.write_text("\n".join([json.dumps(adulterada, ensure_ascii=False), linhas[1]]) + "\n", "utf-8")
        self.assertIn("linha 1", rv.verificar(self.log))
        self.assertEqual(rv.main(["--log", str(self.log), "verificar"]), 1)
        with self.assertRaises(ValueError):
            rv.registrar(self.log, "outro", "CASO-1", "Fulana", {})

    def test_detecta_linha_removida(self):
        for i in range(3):
            rv.registrar(self.log, f"evento_{i}", "CASO-1", "Fulana", {})
        linhas = self.log.read_text("utf-8").splitlines()
        self.log.write_text("\n".join([linhas[0], linhas[2]]) + "\n", "utf-8")
        self.assertIn("linha 2", rv.verificar(self.log))

    def test_log_inexistente_e_integro(self):
        self.assertIsNone(rv.verificar(self.log))


if __name__ == "__main__":
    unittest.main()
