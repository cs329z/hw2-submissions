class Type:
    pass

class BasicType(Type):
    def __init__(self, name):
        self.name = name # 'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto'

    def __repr__(self):
        return f"BasicType({self.name})"

class DynamicArrayType(Type):
    def __init__(self, elem_type):
        self.elem_type = elem_type

    def __repr__(self):
        return f"DynamicArrayType({self.elem_type})"

class StaticArrayType(Type):
    def __init__(self, elem_type, size):
        self.elem_type = elem_type
        self.size = size

    def __repr__(self):
        return f"StaticArrayType({self.elem_type}, {self.size})"

class DelegateType(Type):
    def __init__(self, return_type, param_types):
        self.return_type = return_type
        self.param_types = param_types

    def __repr__(self):
        return f"DelegateType({self.return_type}, {self.param_types})"
