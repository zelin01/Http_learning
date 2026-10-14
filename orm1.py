class Field:
    def __init__(self, column_type, primary_key=False, default=None):
        self.name = None
        self.column_type = column_type
        self.primary_key = primary_key
        self.default = default


class IntegerField(Field):
    def __init__(self, **kw):
        # **kw 把收到的关键字参数原样展开透传给父类
        super().__init__("INTEGER", **kw)


class StringField(Field):
    def __init__(self, max_length=255, **kw):
        super().__init__(f"VARCHAR({max_length})", **kw)


class ModelMeta(type):
    def __new__(mcs, name, bases, attrs):
        print(f"[ModelMeta] 创建类: {name}")
        if name == "Model":
            return super().__new__(mcs, name, bases, attrs)

        fields = {}
        for k, v in list(attrs.items()):
            if isinstance(v, Field):
                print(f"  发现字段: {k} -> {v}")
                v.name = k
                fields[k] = v
        print(f"  收集到的字段: {fields}")

        attrs["__table__"] = attrs.get("__table__", name.lower() + "s")
        attrs["__fields__"] = fields
        for k in fields:
            attrs.pop(k)
        return super().__new__(mcs, name, bases, attrs)


class Model(metaclass=ModelMeta):
    def __init__(self, **kwargs):
        object.__setattr__(self, "_data", {})
        for name, field in self.__fields__.items():
            if name in kwargs:
                value = kwargs[name]
            elif field.default is not None:
                value = field.default() if callable(field.default) else field.default
            else:
                value = None
            self._data[name] = value

    def __getattr__(self, item):
        if item in self.__fields__:
            return self._data.get(item)      # ✅ _data
        raise AttributeError(item)

    def __setattr__(self, key, value):
        if key in self.__fields__:
            self._data[key] = value
        else:
            object.__setattr__(self, key, value)

    def __repr__(self):
        parts = ", ".join(f"{k}={v!r}" for k, v in self._data.items())
        return f"<{self.__class__.__name__} {parts}>"