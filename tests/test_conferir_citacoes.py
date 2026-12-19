"""Testes da conferência de citações. Peça e autos são fictícios (tests/fixtures)."""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import conferir_citacoes as cc  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"


def carregar():
    peca = cc.Texto("peca.md", cc.ler_paginas(FX / "peca.md"))
    fontes = [cc.Texto(p.name, cc.ler_paginas(p)) for p in (FX / "autos_recurso.txt", FX / "autos_sentenca.txt")]
    citacoes = cc.conferir(cc.extrair_citacoes(peca, 8), fontes)
    return peca, fontes, {c["texto"][:30]: c for c in citacoes}


class Conferencia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.peca, cls.fontes, cls.c = carregar()

    def test_literal_apesar_de_quebra_de_linha(self):
        c = self.c["o passageiro foi devidamente i"]
        self.assertEqual(c["status"], "literal")
        self.assertEqual(c["onde"][0], {"arquivo": "autos_recurso.txt", "pagina": "3"})
        self.assertEqual(c["pagina_peca"], "1")

    def test_aspas_que_nao_sao_literais(self):
        c = self.c["limitação aos valores efetivam"]
        self.assertEqual(c["status"], "quase")
        self.assertEqual(c["onde"][0]["pagina"], "4")
        self.assertIn("limitada aos valores", c["texto_da_fonte"])

    def test_reticencias_conferem_cada_pedaco(self):
        self.assertEqual(self.c["o autor [...] não compareceu a"]["status"], "literal")

    def test_aspas_curvas_e_arquivo_sem_paginas(self):
        c = self.c["a ré não exibiu a gravação sol"]
        self.assertEqual(c["status"], "literal")
        self.assertEqual(c["onde"][0], {"arquivo": "autos_sentenca.txt", "pagina": None})
        self.assertEqual(c["pagina_peca"], "2")

    def test_citacao_inexistente(self):
        self.assertEqual(self.c["o consumidor confessou a culpa"]["status"], "nao_localizado")

    def test_frases_absolutas(self):
        alvo = [f for f in cc.frases_absolutas(self.peca) if "sequer" in f["termos"]]
        self.assertEqual(len(alvo), 1)
        self.assertEqual(alvo[0]["frase"], "O recurso sequer menciona a gravação da ligação.")
        self.assertEqual(alvo[0]["pagina_peca"], "2")

    def test_abreviatura_nao_corta_a_frase(self):
        t = cc.Texto("t", [(None, "Jamais se negou que, nos termos do art. 14 do CDC, o fornecedor responde. Outra frase.")])
        frases = cc.frases_absolutas(t)
        self.assertEqual([f["frase"] for f in frases], ["Jamais se negou que, nos termos do art. 14 do CDC, o fornecedor responde."])

    def test_paragrafo_unico_nao_e_termo_absoluto(self):
        t = cc.Texto("t", [(None, "Aplica-se o art. 54, parágrafo único, da Lei nº 9.099/1995 ao caso dos autos.")])
        self.assertEqual(cc.frases_absolutas(t), [])


class Formatos(unittest.TestCase):
    def test_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "peca.docx"
            xml = ('<w:document><w:body><w:p><w:r><w:t>Diz o recurso: “o passageiro foi devidamente </w:t></w:r>'
                   '<w:r><w:t>informado no ato da compra”.</w:t></w:r></w:p></w:body></w:document>')
            with zipfile.ZipFile(arq, "w") as z:
                z.writestr("word/document.xml", xml)
            peca = cc.Texto(arq.name, cc.ler_paginas(arq))
            fontes = [cc.Texto("r", cc.ler_paginas(FX / "autos_recurso.txt"))]
            citacoes = cc.conferir(cc.extrair_citacoes(peca, 8), fontes)
        self.assertEqual([c["status"] for c in citacoes], ["literal"])

    def test_cabecalho_repetido_de_pdf_e_removido(self):
        nomes = ["alfa", "bravo", "charlie", "delta", "eco"]
        paginas = []
        for i, nome in enumerate(nomes, 1):
            miolo = [f"parágrafo {nome} número {n}" for n in range(4)] + ["frase que se repete no miolo de todas as páginas"] \
                + [f"fecho {nome} número {n}" for n in range(4)]
            paginas.append((str(i), "\n".join(["Tribunal Fictício — Processo 000", *miolo, f"Página {i} de 5"])))
        limpas = cc.limpar_repetidas(paginas)
        self.assertNotIn("Tribunal Fictício", limpas[0][1])
        self.assertNotIn("de 5", limpas[2][1])
        self.assertIn("parágrafo charlie número 0", limpas[2][1])
        self.assertIn("fecho charlie número 3", limpas[2][1])
        self.assertIn("frase que se repete no miolo", limpas[2][1])  # repetição no miolo não é cabeçalho


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *args):
        with redirect_stdout(io.StringIO()) as saida:
            rc = cc.main(list(args))
        return rc, saida.getvalue()

    def test_relatorio(self):
        rc, saida = self.rodar(str(FX / "peca.md"), "--autos", str(FX / "autos_recurso.txt"), str(FX / "autos_sentenca.txt"))
        self.assertEqual(rc, 0)
        self.assertIn("5 trechos entre aspas:** 3 literais · 1 quase literais · 1 não localizados", saida)
        self.assertIn("✏️ quase literal", saida)

    def test_pasta_de_autos_ignora_a_propria_peca_e_modo_estrito(self):
        rc, saida = self.rodar(str(FX / "peca.md"), "--autos", str(FX), "--json", "--estrito")
        r = json.loads(saida)
        self.assertEqual(rc, 1)
        self.assertNotIn("peca.md", r["autos"])
        self.assertIn("autos_recurso.txt", r["autos"])


if __name__ == "__main__":
    unittest.main()
