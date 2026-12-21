import punq


class Container:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._container = punq.Container()
        return cls._instance

    def register(self, cls, *, instance=None):
        """
        Register a class or an instance
        """
        if instance is not None:
            self._container.register(cls, instance=instance)
        else:
            self._container.register(cls)

    def resolve(self, cls):
        """
        Resolve a class with dependencies injected
        """
        return self._container.resolve(cls)

