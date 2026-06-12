"""Registre des sources disponibles."""
from .bienici import BienIciSource
from .pap import PapSource
from .seloger import SeLogerSource

SOURCES = {
    "bienici": BienIciSource,
    "pap": PapSource,
    "seloger": SeLogerSource,
    # logic-immo a fusionné avec SeLoger (même plateforme, même DataDome) :
    # couvert par la source "seloger".
}
