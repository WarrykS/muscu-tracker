from fastapi import params
from utils.mistral import caller_credentials

segment = "muscu"
dependencies: tuple[params.Depends, ...] = (params.Depends(caller_credentials),)
