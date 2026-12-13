"""Logger que escreve uma linha JSON por registro na saida padrao."""

from __future__ import annotations

import logging
import sys
import threading

_SETUP_LOCK = threading.Lock()


def json_stdout_logger(name: str) -> logging.Logger:
    """Logger proprio, independente do nivel e dos handlers do logger raiz.

    Cada registro sai em uma linha, sem prefixo, para ser lido como JSON.
    """

    logger = logging.getLogger(name)
    # Os clientes podem criar o logger nas threads das fotos (`listAssigneeOptions`): a
    # trava impede que duas threads passem pelo `if` juntas e deixem dois handlers.
    with _SETUP_LOCK:
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
            logger.propagate = False

    return logger
