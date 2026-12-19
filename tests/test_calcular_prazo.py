"""Testes do cálculo de prazo (CPC, arts. 216, 219, 220 e 224; Lei 9.099/1995, art. 12-A)."""
import datetime as dt
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import calcular_prazo as cp  # noqa: E402

D = dt.date


class Calendario(unittest.TestCase):
    def test_pascoa(self):
        self.assertEqual([cp.pascoa(a) for a in (2024, 2025, 2026, 2027)],
                         [D(2024, 3, 31), D(2025, 4, 20), D(2026, 4, 5), D(2027, 3, 28)])

    def test_feriados_moveis_de_2026(self):
        self.assertIn(D(2026, 4, 3), cp.feriados_base(2026))  # Sexta-feira Santa
        pf = cp.pontos_facultativos(2026)
        self.assertEqual(pf[D(2026, 2, 16)], "segunda de Carnaval")
        self.assertEqual(pf[D(2026, 6, 4)], "Corpus Christi")
        self.assertNotIn(D(2026, 6, 4), cp.feriados_base(2026))  # só entra se o usuário informar


class DiasUteis(unittest.TestCase):
    def test_dez_dias_com_feriado_no_meio(self):
        r = cp.calcular(10, ciencia=D(2026, 11, 17))  # 20/11 é feriado nacional
        self.assertEqual(r["inicio"], D(2026, 11, 18))
        self.assertEqual(r["termo_final"], D(2026, 12, 2))
        self.assertNotIn(D(2026, 11, 20), r["contados"])

    def test_disponibilizacao_publica_no_dia_util_seguinte(self):
        r = cp.calcular(10, disponibilizacao=D(2026, 11, 16))
        self.assertEqual(r["publicacao"], D(2026, 11, 17))
        self.assertEqual(r["termo_final"], D(2026, 12, 2))

    def test_disponibilizacao_na_sexta(self):
        r = cp.calcular(5, disponibilizacao=D(2026, 3, 6))  # publica na segunda 9, começa na terça 10
        self.assertEqual((r["publicacao"], r["inicio"], r["termo_final"]), (D(2026, 3, 9), D(2026, 3, 10), D(2026, 3, 16)))

    def test_dia_da_justica_e_feriado_local(self):
        self.assertEqual(cp.calcular(10, ciencia=D(2026, 12, 1))["termo_final"], D(2026, 12, 16))
        local = cp.Calendario({D(2026, 12, 7): "ponto facultativo"})
        self.assertEqual(cp.calcular(10, ciencia=D(2026, 12, 1), cal=local)["termo_final"], D(2026, 12, 17))
        com_expediente = cp.Calendario(ignorar={D(2026, 12, 8)})
        self.assertEqual(cp.calcular(10, ciencia=D(2026, 12, 1), cal=com_expediente)["termo_final"], D(2026, 12, 15))

    def test_recesso_suspende(self):
        r = cp.calcular(10, ciencia=D(2026, 12, 15))  # 16, 17 e 18/12; retoma em 21/01
        self.assertEqual(r["termo_final"], D(2027, 1, 29))
        self.assertEqual(cp.calcular(10, ciencia=D(2026, 12, 15), cal=cp.Calendario(recesso=False))["termo_final"], D(2026, 12, 30))

    def test_ciencia_dentro_do_recesso(self):
        r = cp.calcular(15, ciencia=D(2027, 1, 5))
        self.assertEqual(r["inicio"], D(2027, 1, 21))
        self.assertEqual(r["termo_final"], D(2027, 2, 10))

    def test_alerta_de_carnaval(self):
        r = cp.calcular(5, ciencia=D(2026, 2, 9))
        self.assertEqual(r["termo_final"], D(2026, 2, 16))
        self.assertTrue(any("Carnaval" in a for a in r["alertas"]))
        cal = cp.Calendario({D(2026, 2, 16): "Carnaval", D(2026, 2, 17): "Carnaval"})
        r = cp.calcular(5, ciencia=D(2026, 2, 9), cal=cal)
        self.assertEqual(r["termo_final"], D(2026, 2, 18))
        self.assertFalse(any("segunda de Carnaval" in a for a in r["alertas"]))


class DiasCorridos(unittest.TestCase):
    def test_vencimento_no_domingo_prorroga(self):
        r = cp.calcular(15, ciencia=D(2026, 3, 6), uteis=False)  # sexta; começa segunda 9; 15º dia = 23/03
        self.assertEqual(r["inicio"], D(2026, 3, 9))
        self.assertEqual(r["termo_final"], D(2026, 3, 23))
        r = cp.calcular(6, ciencia=D(2026, 3, 9), uteis=False)  # 10 a 15/03 (domingo) -> segunda 16
        self.assertEqual(r["termo_final"], D(2026, 3, 16))

    def test_recesso_tambem_suspende(self):
        self.assertEqual(cp.calcular(15, ciencia=D(2026, 12, 10), uteis=False)["termo_final"], D(2027, 1, 26))


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *args):
        with redirect_stdout(io.StringIO()) as saida:
            rc = cp.main(list(args))
        return rc, saida.getvalue()

    def test_texto(self):
        rc, saida = self.rodar("--ciencia", "17/11/2026", "--dias", "10")
        self.assertEqual(rc, 0)
        self.assertTrue(saida.startswith("TERMO FINAL: 02/12/2026 (quarta)"))
        self.assertIn("20/11/2026: Consciência Negra", saida)
        self.assertIn("Confira o calendário do tribunal", saida)

    def test_json_e_feriados(self):
        rc, saida = self.rodar("--ciencia", "2026-12-01", "--dias", "10", "--feriados", "2026-12-07:Ponto facultativo", "--json")
        r = json.loads(saida)
        self.assertEqual(r["termo_final"], "2026-12-17")
        self.assertIn(["2026-12-07", "Ponto facultativo"], r["pulados"])

    def test_erros(self):
        with self.assertRaises(ValueError):
            cp.calcular(0, ciencia=D(2026, 1, 1))
        with self.assertRaises(ValueError):
            cp.calcular(5)


if __name__ == "__main__":
    unittest.main()
