-- Datos de Analítica Fantasy, como en docs/clases.xml. «temporada» es su año de inicio.
-- RLS sin políticas: la API pública de Supabase no puede leer ninguna tabla.

create table temporadas (
    temporada smallint primary key,
    puntos_actualizados timestamptz not null,
    ultima_descarga timestamptz not null
);

create table equipos (
    equipo_id integer primary key,
    nombre text not null
);

create table jugadores (
    temporada smallint not null references temporadas,
    fantasy_id integer not null,
    jugador_id integer, -- une temporadas; falta en algunos que ya no están en LaLiga
    nombre text not null,
    posicion smallint not null check (posicion between 1 and 5), -- 5: entrenador
    equipo_id integer not null references equipos, -- el último, no el de cada jornada
    activo boolean not null,
    primary key (temporada, fantasy_id),
    unique (temporada, jugador_id)
);

-- Solo hay fila si hay puntos.
create table actuaciones (
    temporada smallint not null,
    fantasy_id integer not null,
    jornada smallint not null check (jornada between 1 and 38),
    puntos smallint not null,
    minutos smallint check (minutos >= 0), -- sin minutos, no jugó
    desglose jsonb, -- {concepto: [valor, puntos]}; los entrenadores no tienen
    guardada timestamptz not null default now(),
    corregida timestamptz,
    primary key (temporada, fantasy_id, jornada),
    foreign key (temporada, fantasy_id) references jugadores
);

alter table temporadas enable row level security;
alter table equipos enable row level security;
alter table jugadores enable row level security;
alter table actuaciones enable row level security;
