"""Rotas das mensagens fixadas e salvas (SPEC-034, tag "Mensagens fixadas e salvas").

O roteador e registrado no `create_app` na Base (T011). As 11 operacoes entram com as
historias: fixar e desafixar (T030), favoritas e categorias (historias 2 e 3).
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens fixadas e salvas"])
