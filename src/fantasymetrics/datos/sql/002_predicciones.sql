-- Resultado de los modelos, como en docs/clases.xml. Una predicción guardada no cambia.

create table predicciones (
    temporada smallint not null,
    fantasy_id integer not null,
    jornada smallint not null check (jornada between 1 and 38),
    version_modelo text not null,
    prob_jugar double precision not null check (prob_jugar between 0 and 1),
    puntos_si_juega double precision not null,
    puntos_esperados double precision not null
        generated always as (prob_jugar * puntos_si_juega) stored,
    calculada timestamptz not null,
    primary key (temporada, fantasy_id, jornada),
    foreign key (temporada, fantasy_id) references jugadores
);

alter table predicciones enable row level security;
