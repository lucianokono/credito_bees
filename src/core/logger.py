import logging
import sys


class LoggerEstruturado:
    def __init__(self, logger):
        self._logger = logger
    
    def _formatar(self, msg, **kwargs):
        if kwargs:
            extras = ", ".join(f"{k}={v}" for k, v in kwargs.items())
            return f"{msg} - {extras}"
        return msg
    
    def info(self, msg, **kwargs):
        self._logger.info(self._formatar(msg, **kwargs))
    
    def error(self, msg, **kwargs):
        self._logger.error(self._formatar(msg, **kwargs))
    
    def warning(self, msg, **kwargs):
        self._logger.warning(self._formatar(msg, **kwargs))
    
    def debug(self, msg, **kwargs):
        self._logger.debug(self._formatar(msg, **kwargs))


def setup_logging(level="INFO"):
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler(sys.stdout)]
    )


def obter_logger(name):
    logger_padrao = logging.getLogger(name)
    return LoggerEstruturado(logger_padrao)
