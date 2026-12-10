from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import contextmanager
import threading
from typing import Any

class BaseModelManager(ABC):
    def __init__(self, model_slot: ModelSlot):
        self.model_slot = model_slot
        self.model: Any = None

    @abstractmethod
    def load_model(self) -> None:
        """Loads model to memory"""
        pass

    @abstractmethod
    def unload_model(self) -> None:
        """Unloads model from memory"""
        pass


class ModelSlot:
    def __init__(self):
        self._lock = threading.RLock()
        self.active_manager = None

    @contextmanager
    def use(self, model_manager: BaseModelManager):
        with self._lock:
            if self.active_manager is not None and self.active_manager is not model_manager:
                self.active_manager.unload_model()
                self.active_manager = None

            if self.active_manager is not model_manager:
                model_manager.load_model()
                self.active_manager = model_manager

            yield

    def clear(self):
        """Unlaoads active manager"""
        with self._lock:
            if self.active_manager is not None:
                self.active_manager.unload_model()
                self.active_manager = None
