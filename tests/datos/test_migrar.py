from fantasymetrics.datos.migrar import migrar


def test_migrar_dos_veces_no_repite(conexion):
    assert migrar(conexion) == []


def test_todas_las_tablas_tienen_rls(conexion):
    tablas = conexion.execute(
        "select relname, relrowsecurity from pg_class "
        "where relnamespace = 'prueba'::regnamespace and relkind = 'r'"
    ).fetchall()
    assert len(tablas) == 5
    assert [nombre for nombre, rls in tablas if not rls] == []
