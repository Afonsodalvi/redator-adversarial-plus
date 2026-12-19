"""Testes da busca de jurisprudência. A rede é simulada: nenhum teste acessa a internet."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import buscar_jurisprudencia as bj  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"
NUMERO_OK = "0000001-74.2024.8.08.0024"  # fictício, com dígito verificador válido


class RedeFalsa:
    """Substitui bj.http: responde com os arquivos de tests/fixtures e anota as chamadas."""

    def __init__(self, api_ckan=False, datajud="ok"):
        self.api_ckan, self.datajud, self.chamadas = api_ckan, datajud, []

    def __call__(self, url, dados=None, cabecalhos=None, timeout=90):
        self.chamadas.append((url, dados, cabecalhos))
        if "api-publica.datajud" in url:
            if self.datajud == "401":
                raise bj.ErroFonte("HTTP 401 em api-publica.datajud.cnj.jus.br/x")
            if self.datajud == "vazio":
                return json.dumps({"hits": {"total": {"value": 0}, "hits": []}}).encode()
            return (FX / "datajud_resposta.json").read_bytes()
        if "/api/3/action/package_show" in url:
            if not self.api_ckan:
                raise bj.ErroFonte("HTTP 403 em dadosabertos.web.stj.jus.br/api")
            slug = url.split("id=")[1]
            base = f"{bj.STJ_BASE}/dataset/{slug}/resource"
            if slug == bj.STJ_TEMAS_SLUG:
                recursos = [{"name": "Temas.csv", "url": f"{base}/t1/download/temas.csv", "last_modified": "2026-12-01"},
                            {"name": "Temas.csv", "url": f"{base}/t0/download/temas.csv?dic=1", "last_modified": "2027-01-01"},
                            {"name": "Processos.csv", "url": f"{base}/p1/download/processos.csv", "last_modified": "2026-12-01"}]
            else:
                recursos = [{"name": "20261130.json", "url": f"{base}/r1/download/20261130.json"},
                            {"name": "20261031.json", "url": f"{base}/r2/download/20261031.json"}]
            return json.dumps({"success": True, "result": {"resources": recursos}}).encode()
        if "/dataset/" in url and "/download/" not in url:
            slug = url.rsplit("/", 1)[1]  # a página de cada conjunto aponta para os arquivos daquele conjunto
            if slug == bj.STJ_TEMAS_SLUG:
                base = f"{bj.STJ_BASE}/dataset/{slug}/resource"
                return (f'<a href="{base}/t0/download/dicionariotemas.csv">d</a><a href="{base}/p1/download/processos.csv">p</a>'
                        f'<a href="{base}/t1/download/precedentes.csv">t</a>').encode()
            return (FX / "stj_pagina_conjunto.html").read_bytes().replace(b"/dataset/aaaa/", f"/dataset/{slug}/".encode())
        if url.endswith("temas.csv?dic=1"):  # dicionário de dados com o mesmo nome do arquivo de dados
            return "Coluna;Descrição\nnumeroPrecedente;Número do tema\n".encode()
        if url.endswith("processos.csv"):
            return "sequencialPrecedente;numeroProcesso\n1;9100010\n".encode()
        if url.endswith("temas.csv") or url.endswith("precedentes.csv"):
            return (FX / "stj_temas.csv").read_bytes()
        if url.endswith(".json"):
            mes = url.rsplit("/", 1)[1]
            orgao = {"espelhos-de-acordaos-segunda-secao": "segunda_secao",
                     "espelhos-de-acordaos-terceira-turma": "terceira_turma"}.get(url.split("/")[4], "outro")
            arq = FX / f"stj_{orgao}_{mes}"
            return arq.read_bytes() if arq.exists() else b"[]"
        raise AssertionError(f"chamada inesperada: {url}")


class NumeroCNJ(unittest.TestCase):
    def test_digito_valido_e_tribunal(self):
        info = bj.analisar_numero_cnj(NUMERO_OK)
        self.assertTrue(info["dv_valido"])
        self.assertEqual(info["tribunal_datajud"], "tjes")
        self.assertEqual(info["formatado"], NUMERO_OK)

    def test_digito_trocado(self):
        info = bj.analisar_numero_cnj("0000001-75.2024.8.08.0024")
        self.assertFalse(info["dv_valido"])
        self.assertEqual(info["dv_calculado"], "74")

    def test_aceita_so_digitos_e_outros_ramos(self):
        self.assertTrue(bj.analisar_numero_cnj("00000017420248080024")["dv_valido"])
        casos = {"4.02": "trf2", "5.17": "trt17", "8.26": "tjsp", "8.07": "tjdft"}
        for jtr, alias in casos.items():
            j, tr = jtr.split(".")
            dv = 98 - int(f"0000001{2024}{j}{tr}0001" + "00") % 97
            info = bj.analisar_numero_cnj(f"0000001-{dv:02d}.2024.{j}.{tr}.0001")
            self.assertTrue(info["dv_valido"])
            self.assertEqual(info["tribunal_datajud"], alias)

    def test_numero_malformado(self):
        with self.assertRaises(ValueError):
            bj.analisar_numero_cnj("123")


class Rede(unittest.TestCase):
    def test_bloqueia_host_fora_da_lista(self):
        for url in ("https://exemplo.com/x", "http://dadosabertos.web.stj.jus.br/x",
                    "https://dadosabertos.web.stj.jus.br.exemplo.com/x", "file:///etc/passwd"):
            with self.assertRaises(bj.ErroFonte):
                bj.http(url)


class DataJud(unittest.TestCase):
    def test_encontrado(self):
        rede = RedeFalsa()
        with mock.patch.object(bj, "http", rede):
            r = bj.consultar_datajud(NUMERO_OK)
        url, dados, cab = rede.chamadas[0]
        self.assertTrue(url.endswith("/api_publica_tjes/_search"))
        self.assertEqual(json.loads(dados)["query"]["match"]["numeroProcesso"], "00000017420248080024")
        self.assertTrue(cab["Authorization"].startswith("APIKey "))
        self.assertTrue(r["encontrado"])
        reg = r["registros"][0]
        self.assertEqual(reg["classe"], "Recurso Inominado Cível")
        self.assertEqual(reg["orgao_julgador"], "TURMA RECURSAL FICTÍCIA")
        self.assertEqual(reg["data_ajuizamento"], "01/03/2024")
        self.assertIn("10/06/2025 Provimento", reg["movimentos_de_julgamento"])
        self.assertTrue(any("Trânsito" in m for m in reg["movimentos_de_julgamento"]))

    def test_nao_encontrado_sai_com_2(self):
        with mock.patch.object(bj, "http", RedeFalsa(datajud="vazio")), redirect_stdout(io.StringIO()) as saida:
            rc = bj.main(["processo", NUMERO_OK])
        self.assertEqual(rc, 2)
        self.assertIn("NÃO", saida.getvalue().upper())

    def test_chave_recusada_explica_como_resolver(self):
        with mock.patch.object(bj, "http", RedeFalsa(datajud="401")), redirect_stderr(io.StringIO()) as erro:
            rc = bj.main(["processo", NUMERO_OK])
        self.assertEqual(rc, 3)
        self.assertIn("DATAJUD_API_KEY", erro.getvalue())
        self.assertIn("fontes-confiaveis", erro.getvalue())

    def test_so_digito_nao_usa_rede(self):
        rede = RedeFalsa()
        with mock.patch.object(bj, "http", rede), redirect_stdout(io.StringIO()):
            self.assertEqual(bj.main(["processo", NUMERO_OK, "--so-digito"]), 0)
            self.assertEqual(bj.main(["processo", "0000001-75.2024.8.08.0024", "--so-digito"]), 2)
        self.assertEqual(rede.chamadas, [])


class STJ(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def pesquisar(self, termos, rede=None, **kw):
        kw.setdefault("avisar", False)
        with mock.patch.object(bj, "http", rede or RedeFalsa()):
            return bj.pesquisar_stj(termos, kw.pop("orgaos", ["terceira-turma", "segunda-secao"]), kw.pop("meses", 6),
                                    self.cache, **kw)

    def test_ordem_forca_depois_recencia(self):
        r = self.pesquisar(["transporte aéreo", "dever de informação"])
        numeros = [a["numero"] for a in r["resultados"]]
        # repetitivo da Seção > acórdão comum da Seção > Turma mais recente > Turma mais antiga
        self.assertEqual(numeros, ["9100010", "9100011", "9100001", "9100003"])
        self.assertIn("927", r["resultados"][0]["forca"])
        self.assertIn("Seção", r["resultados"][1]["forca"])
        self.assertIn("Turma", r["resultados"][2]["forca"])

    def test_area_privado_inclui_secao_e_turmas(self):
        r = self.pesquisar(["transporte aéreo", "dever de informação"], orgaos=bj.STJ_AREAS["privado"])
        self.assertEqual([a["numero"] for a in r["resultados"]], ["9100010", "9100011", "9100001", "9100003"])

    def test_forca_vem_do_orgao_do_proprio_acordao(self):
        turma = {"nomeOrgaoJulgador": "TERCEIRA TURMA"}
        self.assertEqual(bj.stj_classificar(turma, 3), (1, "Turma (persuasivo)"))  # mesmo em arquivo de outro conjunto
        self.assertEqual(bj.stj_classificar({"nomeOrgaoJulgador": "CORTE ESPECIAL"}, 1)[0], 3)
        self.assertEqual(bj.stj_classificar({"nomeOrgaoJulgador": "PRIMEIRA SEÇÃO", "tema": "Tema 1"}, 1)[0], 5)
        self.assertEqual(bj.stj_classificar({}, 2)[0], 2)

    def test_citacao_formatada(self):
        a = self.pesquisar(["negativa de embarque"])["resultados"][0]
        self.assertEqual(a["citacao"], "STJ, REsp 9.100.001, Rel. Min. Fulana de Tal Fictícia, Terceira Turma, "
                                       "j. 27/10/2026, DJEN 03/11/2026")
        self.assertEqual(a["registro"], "2026/0900001-1")
        self.assertTrue(a["conferir_em"].startswith("https://processo.stj.jus.br/"))
        self.assertIn("NEGATIVA DE EMBARQUE", a["trecho_ementa"])

    def test_busca_ignora_acentos_e_caixa(self):
        self.assertEqual(self.pesquisar(["TRANSPORTE AEREO", "informacao"])["total"], 4)

    def test_todos_os_termos_ou_qualquer(self):
        self.assertEqual(self.pesquisar(["honorários", "embarque"])["total"], 0)
        self.assertEqual(self.pesquisar(["honorários", "embarque"], qualquer=True)["total"], 2)

    def test_filtros(self):
        self.assertEqual(self.pesquisar(["transporte aéreo"], desde="2026-10-01")["total"], 2)
        self.assertEqual(self.pesquisar(["transporte aéreo"], classe="eresp")["total"], 1)
        self.assertEqual(self.pesquisar(["transporte aéreo"], relator="fulana")["total"], 2)
        self.assertEqual(len(self.pesquisar(["transporte aéreo"], maximo=1)["resultados"]), 1)

    def test_meses_limita_arquivos(self):
        r = self.pesquisar(["transporte aéreo"], orgaos=["terceira-turma"], meses=1)
        self.assertEqual([a["numero"] for a in r["resultados"]], ["9100001"])
        self.assertEqual(len(r["arquivos"]), 1)

    def test_api_do_portal_tambem_funciona(self):
        r = self.pesquisar(["transporte aéreo"], rede=RedeFalsa(api_ckan=True))
        self.assertEqual(r["total"], 4)

    def test_cache_evita_novo_download(self):
        rede = RedeFalsa()
        self.pesquisar(["transporte aéreo"], rede=rede)
        primeira = len(rede.chamadas)
        self.pesquisar(["embarque"], rede=rede)
        self.assertEqual(len(rede.chamadas), primeira)

    def test_sem_rede_sai_com_3_e_orienta(self):
        def sem_rede(*a, **k):
            raise bj.ErroFonte("sem acesso a dadosabertos.web.stj.jus.br (bloqueado)")
        with mock.patch.object(bj, "http", sem_rede), redirect_stderr(io.StringIO()) as erro:
            rc = bj.main(["--cache", str(self.cache), "stj", "embarque"])
        self.assertEqual(rc, 3)
        self.assertIn("lib/fontes-confiaveis.md", erro.getvalue())

    def test_saida_texto_e_json(self):
        with mock.patch.object(bj, "http", RedeFalsa()):
            with redirect_stdout(io.StringIO()) as texto:
                self.assertEqual(bj.main(["--cache", str(self.cache), "stj", "embarque", "--area", "privado"]), 0)
            with redirect_stdout(io.StringIO()) as js:
                self.assertEqual(bj.main(["--json", "--cache", str(self.cache), "stj", "embarque"]), 0)
        self.assertIn("REsp 9.100.001", texto.getvalue())
        self.assertIn("Antes de citar", texto.getvalue())
        self.assertEqual(json.loads(js.getvalue())["total"], 1)


class Temas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def pesquisar(self, termos, **kw):
        with mock.patch.object(bj, "http", RedeFalsa(api_ckan=True)):
            return bj.pesquisar_temas(termos, self.cache, avisar=False, **kw)

    def test_tese_vigente_vem_primeiro_e_alertas(self):
        r = self.pesquisar(["transporte aéreo"])
        self.assertEqual([t["numero"] for t in r["resultados"]][0], "9999")
        por_numero = {t["numero"]: t for t in r["resultados"]}
        self.assertEqual(por_numero["9999"]["alerta"], "")
        self.assertIn("sem tese firmada", por_numero["9998"]["alerta"])
        self.assertIn("CANCELADO", por_numero["9997"]["alerta"])

    def test_pagina_do_conjunto_com_outros_nomes_de_arquivo(self):
        with mock.patch.object(bj, "http", RedeFalsa(api_ckan=False)):
            r = bj.pesquisar_temas(["transporte aéreo"], self.cache, avisar=False)
        self.assertEqual(r["total"], 3)
        self.assertIn("cod_tema_inicial=9999", r["resultados"][0]["conferir_em"])

    def test_por_numero(self):
        r = self.pesquisar([], numero="Tema 9998")
        self.assertEqual(r["total"], 1)
        self.assertIn("fidelidade", r["resultados"][0]["questao"])

    def test_csv_com_virgula_e_latin1(self):
        bruto = 'numeroPrecedente,situacao,teseFirmada\n"1","Acórdão Publicado","Tese com vírgula, e acento"\n'.encode("latin-1")
        linhas = bj.ler_csv_tolerante(bruto)
        self.assertEqual(linhas[0]["tesefirmada"], "Tese com vírgula, e acento")

    def test_saida_texto(self):
        with mock.patch.object(bj, "http", RedeFalsa(api_ckan=True)), redirect_stdout(io.StringIO()) as saida:
            self.assertEqual(bj.main(["--cache", str(self.cache), "temas", "transporte aéreo"]), 0)
        self.assertIn("9999", saida.getvalue())
        self.assertIn("CANCELADO", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
