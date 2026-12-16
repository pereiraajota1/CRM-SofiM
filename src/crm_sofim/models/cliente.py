'''Modelo para clientes'''
from dataclasses import dataclass
from datetime import date


from crm_sofim.utils.validators import (
    formatar_instagram,
    limpar_numeros,
    validar_documento,
    validar_email,
)


@dataclass
class Cliente: # pylint: disable=too-many-instance-attributes
    '''Classe que cria o cliente'''
    id: str
    nome_empresa: str
    razao_social: str
    telefone: str
    email: str
    whatsapp: str
    instagram: str
    acesso_perfil: bool
    responsavel: str
    documento: str #CNPJ ou CPF do cliente
    rua: str
    cidade: str
    cep: str
    ativo: bool = True
    data_cadastro: date = None


    def __post_init__(self):
        """Valida e padroniza os dados do cliente após a criação."""
        if not self.nome_empresa.strip():
            raise ValueError("O nome da empresa é obrigatório.")

        if not validar_documento(self.documento):
            raise ValueError(
                "Documento inválido. Informe um CPF (11 dígitos) ou CNPJ (14 dígitos)."
            )
        if not validar_email(self.email):
            raise ValueError("E-mail inválido.")

        self.nome_empresa = self.nome_empresa.strip()
        self.razao_social = self.razao_social.strip()
        self.email = self.email.strip().lower()
        self.documento = limpar_numeros(self.documento)
        self.telefone = limpar_numeros(self.telefone)
        self.whatsapp = limpar_numeros(self.whatsapp)
        self.cep = limpar_numeros(self.cep)
        self.instagram = formatar_instagram(self.instagram)

        if self.data_cadastro is None:
            self.data_cadastro = date.today()


    def to_dict(self) -> dict:
        """Converte o objeto Cliente para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "nome_empresa": self.nome_empresa,
            "razao_social": self.razao_social,
            "telefone": self.telefone,
            "email": self.email,
            "whatsapp": self.whatsapp,
            "instagram": self.instagram,
            "acesso_perfil": self.acesso_perfil,
            "responsavel": self.responsavel,
            "documento": self.documento,
            "rua": self.rua,
            "cidade": self.cidade,
            "cep": self.cep,
            "ativo": self.ativo,
            "data_cadastro": self.data_cadastro.isoformat(),
        }


    @classmethod
    def from_dict(cls, data: dict) -> "Cliente":
        """Reconstrói um objeto Cliente a partir de uma linha (dicionário) da planilha."""
        return cls(
            id=str(data["id"]),
            nome_empresa=str(data["nome_empresa"]),
            razao_social=str(data["razao_social"]),
            telefone=str(data["telefone"]),
            email=str(data["email"]),
            whatsapp=str(data["whatsapp"]),
            instagram=str(data["instagram"]),
            acesso_perfil=str(data["acesso_perfil"]).strip().upper() == "TRUE",
            responsavel=str(data["responsavel"]),
            documento=str(data["documento"]),
            rua=str(data["rua"]),
            cidade=str(data["cidade"]),
            cep=str(data["cep"]),
            ativo=str(data["ativo"]).strip().upper() == "TRUE",
            data_cadastro=date.fromisoformat(str(data["data_cadastro"])),
        )
