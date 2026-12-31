from importlib.metadata import version

import fantasymetrics


def test_paquete_instalado():
    assert fantasymetrics.__doc__
    assert version("fantasymetrics")
