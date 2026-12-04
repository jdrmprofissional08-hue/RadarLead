"""Base abstrata das classes de domínio (hierarquia de herança do projeto).

    EntidadeDominio (abstrata)
    ├── EntidadePersistida (abstrata)   identidade = id gerado pelo banco
    │   ├── Perfil
    │   ├── Prospeccao
    │   ├── EmpresaUsuaria
    │   └── Produto
    ├── Empresa                         identidade = CNPJ
    └── Lead                            identidade = CNPJ

Cada subclasse implementa o que é só dela (to_dict, identidade, resumo); o
restante do sistema trata qualquer entidade do mesmo jeito (polimorfismo).
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class EntidadeDominio(ABC):
    """Contrato comum: converter para dicionário, ter identidade e se resumir."""

    def __post_init__(self):
        # gancho chamado pelos dataclasses; as subclasses validam seus campos
        # e chamam super().__post_init__() para manter a cadeia
        pass

    @abstractmethod
    def to_dict(self) -> dict:
        """Formato simples (JSON) da entidade."""

    @property
    @abstractmethod
    def identidade(self):
        """O que distingue esta entidade das outras do mesmo tipo."""

    @abstractmethod
    def resumo(self) -> str:
        """Texto curto e legível, usado por __str__."""

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.resumo()}"

    # __repr__ vem do @dataclass das subclasses (mostra todos os campos)


class EntidadePersistida(EntidadeDominio):
    """Entidade que o banco numera: tem o atributo 'id' (None até ser salva)."""

    id: object = None

    @property
    def identidade(self):
        return self.id

    @property
    def foi_salva(self) -> bool:
        return self.id is not None
