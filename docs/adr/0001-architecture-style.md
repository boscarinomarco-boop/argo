# ADR 0001 — Modular Monolith

**Stato:** accepted

## Decisione

ARGO adotta un modular monolith con dependency inversion e composition root esplicito.

## Motivo

È un prodotto locale, inizialmente single-user, con bisogno di iterazione rapida e transazioni semplici. Microservizi e code aumenterebbero distribuzione, deployment e debugging senza vantaggio attuale.

## Conseguenze

- un repository e un processo;
- moduli con contratti chiari;
- possibilità futura di estrarre componenti solo sulla base di metriche reali;
- disciplina necessaria per evitare dipendenze circolari.
