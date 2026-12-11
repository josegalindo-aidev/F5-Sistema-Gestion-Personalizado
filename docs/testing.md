# Testing y TDD

## Ciclo
1. Red: escribir una prueba que falle por la razón esperada.
2. Green: implementar el mínimo código para pasarla.
3. Refactor: mejorar el diseño sin alterar el comportamiento.

| Tipo | Alcance |
|---|---|
| Unitarias | Dominio y casos de uso |
| Integración | Repositorios, ORM y base de datos |
| API | Contrato HTTP y validaciones |

Comandos: `pytest`, `pytest -m unit`, `pytest -m integration` y `pytest --cov=restaurante`.

La cobertura se publica como informacion (`fail_under = 0`) mientras se construye la suite inicial. El unico test actual comprueba la jerarquia de excepciones; el sprint debe incorporar pruebas de rutas, repositorios y una prueba de integracion contra MySQL local antes de exigir un porcentaje minimo.
