# PENDIENTES · P7 (lo que necesita a Jeremy)

- [ ] **Conseguir un agente aduanal socio** (requisito de la lista auditada antes de vender; ver N10 `negocio/ALIANZA-AGENTE-ADUANAL.md`). Que revise las reglas de conciliación, las tolerancias y la lista T-MEC.
- [ ] Revisar con ese agente las reglas de origen de ejemplo (`config/reglas_origen_demo.json`): no son el Anexo 4-B.
- [x] Activar el CI: el workflow está en `docs/ci/pruebas.yml` (el token de `gh` no tiene permiso `workflow`). — **Hecho 2026-12-03**: workflow en `.github/workflows/`, primera ejecución en verde.
- [ ] Video de 60-90 s de la pantalla de revisión y del módulo T-MEC (no hecho).
- [ ] Para producción: servidor (FastAPI o similar), cuentas nominales, registro de decisiones inalterable, base de datos cifrada por cliente.
- [ ] Probar con documentos reales anonimizados de un cliente (solo con acuerdo firmado): las cifras bajarán respecto a este dataset sintético.
- [ ] Mejorar la letra a mano (hoy ~50 % de acierto): un OCR de escritura a mano o un modelo local, siempre con la misma cola de revisión.
