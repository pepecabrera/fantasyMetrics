import random

import pandas as pd
import pytest

from fantasymetrics.modelos.esperados import CANDIDATOS, esperados, predecir
from fantasymetrics.modelos.variables import VARIABLES

pytestmark = pytest.mark.parametrize("candidato", CANDIDATOS)


def fila(azar, **otros):
    """Juega más quien jugó las últimas, y puntúa más quien venía puntuando."""
    frecuencia, media = azar.choice([0.2, 0.4, 0.6, 0.8, 1]), azar.uniform(0, 10)
    jugo = azar.random() < frecuencia
    return {
        **{v: azar.random() for v in VARIABLES},
        **{"jugado_5": frecuencia, "jugado_10": frecuencia},
        **{"puntos_5": media, "puntos_10": media, "puntos_20": media},
        **{"ausencia": azar.randint(1, 10), "posicion": azar.randint(1, 4)},
        "jugo": float(jugo),
        "puntos": media + azar.uniform(-3, 3) if jugo else None,
    } | otros


@pytest.fixture(scope="module")
def pasado():
    azar = random.Random(0)
    return pd.DataFrame([fila(azar) for _ in range(2000)]).astype({"puntos": float})


@pytest.fixture(scope="module")
def jornada():
    """Cuatro delanteros: juega poco o siempre, y puntúa poco o mucho. Índice sin ordenar."""
    azar = random.Random(1)
    casos = [(0.2, 2), (0.2, 8), (1, 2), (1, 8)]
    filas = [
        fila(azar, jugado_5=f, jugado_10=f, puntos_5=m, puntos_10=m, puntos_20=m, posicion=4)
        for f, m in casos
    ]
    return pd.DataFrame(filas, index=[7, 3, 9, 1])[VARIABLES]


def test_aprende_quien_juega_y_cuanto_puntua(candidato, pasado, jornada):
    predicho = predecir(candidato, pasado, jornada)
    assert predicho.index.tolist() == [7, 3, 9, 1]
    assert predicho["prob_jugar"].tolist() == pytest.approx([0.2, 0.2, 1, 1], abs=0.15)
    assert predicho["puntos_si_juega"].tolist() == pytest.approx([2, 8, 2, 8], abs=1)


def test_los_esperados_son_la_probabilidad_por_los_puntos(candidato, pasado, jornada):
    predicho = predecir(candidato, pasado, jornada)
    assert esperados(candidato)(pasado, jornada).tolist() == pytest.approx(
        (predicho["prob_jugar"] * predicho["puntos_si_juega"]).tolist()
    )


def test_los_puntos_solo_se_aprenden_de_quien_jugo(candidato, pasado, jornada):
    # Un suplente amonestado tiene puntos sin jugar.
    amonestados = pasado.assign(puntos=pasado["puntos"].where(pasado["jugo"] == 1, -99))
    pd.testing.assert_frame_equal(
        predecir(candidato, amonestados, jornada), predecir(candidato, pasado, jornada)
    )


def test_no_aprende_de_las_filas_que_no_cuentan(candidato, pasado, jornada):
    azar = random.Random(2)
    fuera = [fila(azar, ausencia=a, jugo=1.0, puntos=99.0) for a in (11, float("nan")) * 200]
    pd.testing.assert_frame_equal(
        predecir(candidato, pd.concat([pasado, pd.DataFrame(fuera)]), jornada),
        predecir(candidato, pasado, jornada),
    )
