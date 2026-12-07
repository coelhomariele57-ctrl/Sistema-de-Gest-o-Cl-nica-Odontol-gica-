"""
Sistema de Gestão - Consultório Odontológico
============================================

Projeto de estudo em Python que simula a rotina de uma clínica:
cadastro de pacientes e dentistas, agendamento com detecção de conflito
de horário, fila de espera, controle de estoque por validade e relatório
gerencial com estatísticas.

Conceitos aplicados:
- Orientação a Objetos (classes, herança, encapsulamento)
- Estruturas de dados (fila com deque)
- Banco de dados relacional (SQLite)
- Algoritmos (verificação de conflito, FEFO, ordenação)
- Estatística (média, mediana, desvio padrão)

Como rodar:  python main.py
"""

import os
import sqlite3
import statistics
from collections import Counter, deque
from datetime import date, timedelta

DB_ARQUIVO = "clinica_demo.db"


def formatar_data(d):
    """Converte um objeto date para o formato DD/MM/AAAA."""
    return d.strftime("%d/%m/%Y")


# ============================================================
# 1. ORIENTAÇÃO A OBJETOS
# ============================================================

class Pessoa:
    """Classe base (herança) para Paciente e Dentista."""

    def __init__(self, nome, cpf, telefone):
        self.nome = nome
        self.cpf = cpf
        self.telefone = telefone

    def apresentar(self):
        return f"Nome: {self.nome} | CPF: {self.cpf} | Tel: {self.telefone}"


class Paciente(Pessoa):
    """Paciente da clínica. A data de nascimento é um objeto date."""

    def __init__(self, nome, cpf, telefone, data_nascimento):
        super().__init__(nome, cpf, telefone)
        self.data_nascimento = data_nascimento

    def calcular_idade(self, hoje=None):
        hoje = hoje or date.today()
        nasc = self.data_nascimento
        # Subtrai 1 se o aniversário ainda não chegou neste ano
        return hoje.year - nasc.year - ((hoje.month, hoje.day) < (nasc.month, nasc.day))

    def apresentar(self):
        return f"{super().apresentar()} | Idade: {self.calcular_idade()} anos"


class Dentista(Pessoa):
    """Dentista da clínica, identificado pelo número do CRO."""

    def __init__(self, nome, cpf, telefone, cro, especialidade):
        super().__init__(nome, cpf, telefone)
        self.cro = cro
        self.especialidade = especialidade

    def apresentar(self):
        return (f"{super().apresentar()} | CRO: {self.cro} | "
                f"Especialidade: {self.especialidade}")


class Consulta:
    """
    Consulta odontológica.
    Status possíveis: agendada, confirmada, realizada, cancelada.
    """

    def __init__(self, paciente, dentista, data, horario, procedimento,
                 valor, status="agendada", id=None):
        self.id = id
        self.paciente = paciente
        self.dentista = dentista
        self.data = data            # objeto date
        self.horario = horario      # texto "HH:MM"
        self.procedimento = procedimento
        self.valor = valor
        self.status = status

    def __str__(self):
        return (f"  [{self.status.capitalize()}] {formatar_data(self.data)} "
                f"{self.horario} | Paciente: {self.paciente.nome} | "
                f"Dentista: {self.dentista.nome} | "
                f"Procedimento: {self.procedimento} | Valor: R$ {self.valor:.2f}")


# ============================================================
# 2. BANCO DE DADOS (SQLite)
# ============================================================

class BancoDados:
    """
    Camada de acesso ao banco SQLite. Os dados ficam salvos em arquivo,
    então continuam existindo depois que o programa fecha.
    """

    def __init__(self, arquivo=DB_ARQUIVO):
        self.conn = sqlite3.connect(arquivo)
        self.conn.row_factory = sqlite3.Row
        self._criar_tabelas()

    def _criar_tabelas(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS pacientes (
                cpf TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                telefone TEXT,
                data_nascimento TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS dentistas (
                cro TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                cpf TEXT,
                telefone TEXT,
                especialidade TEXT
            );
            CREATE TABLE IF NOT EXISTS consultas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_cpf TEXT NOT NULL REFERENCES pacientes(cpf),
                dentista_cro TEXT NOT NULL REFERENCES dentistas(cro),
                data TEXT NOT NULL,
                horario TEXT NOT NULL,
                procedimento TEXT NOT NULL,
                valor REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'agendada'
            );
            CREATE TABLE IF NOT EXISTS estoque (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material TEXT NOT NULL,
                quantidade INTEGER NOT NULL,
                validade TEXT NOT NULL
            );
        """)

    # --- conversão de linhas do banco em objetos ---
    @staticmethod
    def _montar_paciente(linha):
        return Paciente(linha["nome"], linha["cpf"], linha["telefone"],
                        date.fromisoformat(linha["data_nascimento"]))

    @staticmethod
    def _montar_dentista(linha):
        return Dentista(linha["nome"], linha["cpf"], linha["telefone"],
                        linha["cro"], linha["especialidade"])

    def _montar_consulta(self, linha):
        return Consulta(
            self.buscar_paciente(linha["paciente_cpf"]),
            self.buscar_dentista(linha["dentista_cro"]),
            date.fromisoformat(linha["data"]),
            linha["horario"],
            linha["procedimento"],
            linha["valor"],
            linha["status"],
            linha["id"],
        )

    # --- pacientes ---
    def cadastrar_paciente(self, p):
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO pacientes VALUES (?, ?, ?, ?)",
                    (p.cpf, p.nome, p.telefone, p.data_nascimento.isoformat()))
            print(f"  OK: paciente '{p.nome}' cadastrado.")
            return True
        except sqlite3.IntegrityError:
            print(f"  ERRO: CPF {p.cpf} já cadastrado.")
            return False

    def buscar_paciente(self, cpf):
        linha = self.conn.execute(
            "SELECT * FROM pacientes WHERE cpf = ?", (cpf,)).fetchone()
        return self._montar_paciente(linha) if linha else None

    def listar_pacientes(self):
        linhas = self.conn.execute("SELECT * FROM pacientes ORDER BY nome").fetchall()
        if not linhas:
            print("  Nenhum paciente cadastrado.")
        for linha in linhas:
            print(f"  - {self._montar_paciente(linha).apresentar()}")

    # --- dentistas ---
    def cadastrar_dentista(self, d):
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO dentistas VALUES (?, ?, ?, ?, ?)",
                    (d.cro, d.nome, d.cpf, d.telefone, d.especialidade))
            print(f"  OK: dentista '{d.nome}' cadastrado.")
            return True
        except sqlite3.IntegrityError:
            print(f"  ERRO: CRO {d.cro} já cadastrado.")
            return False

    def buscar_dentista(self, cro):
        linha = self.conn.execute(
            "SELECT * FROM dentistas WHERE cro = ?", (cro,)).fetchone()
        return self._montar_dentista(linha) if linha else None

    # --- consultas ---
    def agendar_consulta(self, c):
        """ALGORITMO: só agenda se o dentista estiver livre no horário."""
        conflito = self.conn.execute(
            "SELECT 1 FROM consultas WHERE dentista_cro = ? AND data = ? "
            "AND horario = ? AND status != 'cancelada'",
            (c.dentista.cro, c.data.isoformat(), c.horario)).fetchone()
        if conflito:
            print(f"  ERRO: conflito! {c.dentista.nome} já tem consulta em "
                  f"{formatar_data(c.data)} às {c.horario}.")
            return False
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO consultas (paciente_cpf, dentista_cro, data, "
                "horario, procedimento, valor, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (c.paciente.cpf, c.dentista.cro, c.data.isoformat(),
                 c.horario, c.procedimento, c.valor, c.status))
        c.id = cursor.lastrowid
        print(f"  OK: consulta agendada: {c.paciente.nome} em "
              f"{formatar_data(c.data)} às {c.horario}.")
        return True

    def _atualizar_status(self, c, novo_status):
        with self.conn:
            self.conn.execute(
                "UPDATE consultas SET status = ? WHERE id = ?", (novo_status, c.id))
        c.status = novo_status

    def confirmar_consulta(self, c):
        if c.status != "agendada":
            print(f"  ERRO: só é possível confirmar consultas agendadas "
                  f"(status atual: {c.status}).")
            return
        self._atualizar_status(c, "confirmada")
        print(f"  OK: consulta de {c.paciente.nome} confirmada para "
              f"{formatar_data(c.data)} às {c.horario}.")

    def realizar_consulta(self, c):
        if c.status not in ("agendada", "confirmada"):
            print(f"  ERRO: consulta não pode ser realizada (status: {c.status}).")
            return
        self._atualizar_status(c, "realizada")
        print(f"  OK: consulta realizada: {c.procedimento} - R$ {c.valor:.2f}")

    def cancelar_consulta(self, c):
        if c.status in ("realizada", "cancelada"):
            print(f"  ERRO: consulta não pode ser cancelada (status: {c.status}).")
            return
        self._atualizar_status(c, "cancelada")
        print(f"  OK: consulta de {c.paciente.nome} cancelada.")

    def consultas_do_dia(self, data):
        linhas = self.conn.execute(
            "SELECT * FROM consultas WHERE data = ? ORDER BY horario",
            (data.isoformat(),)).fetchall()
        return [self._montar_consulta(l) for l in linhas]

    def todas_consultas(self):
        linhas = self.conn.execute(
            "SELECT * FROM consultas ORDER BY data, horario").fetchall()
        return [self._montar_consulta(l) for l in linhas]


# ============================================================
# 3. ESTRUTURAS DE DADOS E ALGORITMOS
# ============================================================

class FilaEspera:
    """
    Fila de espera (FIFO: primeiro a entrar, primeiro a sair).
    Usa deque, que remove do início de forma eficiente.
    """

    def __init__(self):
        self._fila = deque()

    def entrar(self, paciente):
        self._fila.append(paciente)
        print(f"  -> {paciente.nome} entrou na fila. Posição: {len(self._fila)}")

    def chamar_proximo(self):
        if not self._fila:
            print("  -> Fila vazia.")
            return None
        proximo = self._fila.popleft()
        print(f"  -> Chamando: {proximo.nome}")
        return proximo

    def tamanho(self):
        return len(self._fila)

    def mostrar(self):
        if not self._fila:
            print("  Fila vazia.")
        for i, paciente in enumerate(self._fila, start=1):
            print(f"  {i}. {paciente.nome}")


class EstoqueInsumos:
    """
    Controle de estoque por lotes, usando a regra FEFO
    (First Expired, First Out): sai primeiro o lote que vence antes.
    Lotes já vencidos nunca são usados.
    """

    def __init__(self, banco):
        self.conn = banco.conn

    def adicionar(self, material, quantidade, validade):
        with self.conn:
            self.conn.execute(
                "INSERT INTO estoque (material, quantidade, validade) VALUES (?, ?, ?)",
                (material, quantidade, validade.isoformat()))
        print(f"  + Adicionado: {material} ({quantidade} un.) | "
              f"Validade: {formatar_data(validade)}")

    def usar(self, material, quantidade, hoje=None):
        hoje = hoje or date.today()
        linhas = self.conn.execute(
            "SELECT id, material, quantidade, validade FROM estoque "
            "WHERE quantidade > 0 AND validade >= ? ORDER BY validade ASC",
            (hoje.isoformat(),)).fetchall()
        lotes = [l for l in linhas if l["material"].lower() == material.lower()]

        if not lotes:
            print(f"  ERRO: '{material}' não encontrado (ou todos os lotes vencidos).")
            return False

        disponivel = sum(l["quantidade"] for l in lotes)
        if disponivel < quantidade:
            print(f"  ERRO: estoque insuficiente de {material}. "
                  f"Disponível: {disponivel} un.")
            return False

        faltam = quantidade
        with self.conn:
            for lote in lotes:  # já ordenados do que vence primeiro
                if faltam == 0:
                    break
                retirar = min(lote["quantidade"], faltam)
                self.conn.execute(
                    "UPDATE estoque SET quantidade = quantidade - ? WHERE id = ?",
                    (retirar, lote["id"]))
                faltam -= retirar
        print(f"  - Usado: {quantidade} un. de {material}. "
              f"Restante: {disponivel - quantidade} un.")
        return True

    def mostrar(self):
        linhas = self.conn.execute(
            "SELECT * FROM estoque WHERE quantidade > 0 ORDER BY validade").fetchall()
        if not linhas:
            print("  Estoque vazio.")
        for l in linhas:
            print(f"  - {l['material']}: {l['quantidade']} un. | "
                  f"Validade: {formatar_data(date.fromisoformat(l['validade']))}")

    def verificar_vencimentos(self, dias_alerta=30, hoje=None):
        hoje = hoje or date.today()
        print("\n  === Verificação de Validade ===")
        linhas = self.conn.execute(
            "SELECT * FROM estoque WHERE quantidade > 0 ORDER BY validade").fetchall()
        alerta = False
        for l in linhas:
            dias = (date.fromisoformat(l["validade"]) - hoje).days
            if dias < 0:
                print(f"  ALERTA: {l['material']} VENCIDO há {-dias} dia(s)!")
                alerta = True
            elif dias <= dias_alerta:
                print(f"  ALERTA: {l['material']} vence em {dias} dia(s)!")
                alerta = True
        if not alerta:
            print("  Nenhum material próximo do vencimento.")


def verificar_lembretes(banco, data):
    """
    Regra: SE a consulta é na data informada E ainda não foi confirmada
    ENTÃO enviar lembrete ao paciente.
    """
    print(f"\n  === Lembretes para {formatar_data(data)} ===")
    pendentes = [c for c in banco.consultas_do_dia(data) if c.status == "agendada"]
    for c in pendentes:
        print(f"  Enviar lembrete para {c.paciente.nome} "
              f"({c.paciente.telefone}) - {c.horario} | {c.procedimento}")
    if not pendentes:
        print("  Todas as consultas já estão confirmadas.")


# ============================================================
# 4. ESTATÍSTICA - Relatório gerencial
# ============================================================

def gerar_relatorio(banco):
    print("\n" + "=" * 55)
    print(" RELATÓRIO GERENCIAL DO CONSULTÓRIO")
    print("=" * 55)

    consultas = banco.todas_consultas()
    realizadas = [c for c in consultas if c.status == "realizada"]
    canceladas = [c for c in consultas if c.status == "cancelada"]
    em_aberto = [c for c in consultas if c.status in ("agendada", "confirmada")]

    print(f"\n  Total de consultas   : {len(consultas)}")
    print(f"  Realizadas           : {len(realizadas)}")
    print(f"  Em aberto            : {len(em_aberto)}")
    print(f"  Canceladas           : {len(canceladas)}")
    if consultas:
        print(f"  Taxa de cancelamento : {len(canceladas) / len(consultas) * 100:.1f}%")

    if not realizadas:
        print("\n  Sem dados financeiros ainda.")
        return

    valores = [c.valor for c in realizadas]
    print("\n  --- Indicadores Financeiros ---")
    print(f"  Receita total       : R$ {sum(valores):.2f}")
    print(f"  Ticket médio        : R$ {statistics.mean(valores):.2f}")
    print(f"  Valor mediano       : R$ {statistics.median(valores):.2f}")
    if len(valores) > 1:
        print(f"  Desvio padrão       : R$ {statistics.stdev(valores):.2f}")

    print("\n  --- Procedimentos Realizados ---")
    for procedimento, qtd in Counter(c.procedimento for c in realizadas).most_common():
        print(f"  - {procedimento}: {qtd} vez(es)")

    print("\n  --- Faixa Etária dos Pacientes Atendidos ---")
    idades = [c.paciente.calcular_idade() for c in realizadas]
    print(f"  Idade mínima : {min(idades)} anos")
    print(f"  Idade máxima : {max(idades)} anos")
    print(f"  Idade média  : {statistics.mean(idades):.1f} anos")
    print("\n" + "=" * 55)


# ============================================================
# DEMONSTRAÇÃO DO SISTEMA
# ============================================================

def main():
    # Recomeça a demonstração do zero a cada execução
    if os.path.exists(DB_ARQUIVO):
        os.remove(DB_ARQUIVO)

    print("=" * 55)
    print(" SISTEMA DE GESTÃO - CONSULTÓRIO ODONTOLÓGICO")
    print("=" * 55)

    db = BancoDados()
    hoje = date.today()
    amanha = hoje + timedelta(days=1)

    print("\n[1] CADASTRO DE DENTISTAS")
    print("-" * 40)
    dra_ana = Dentista("Dra. Ana Paula", "000.000.000-01", "(00) 90000-0001",
                       "CRO-MG 12345", "Clínica Geral")
    dr_carlos = Dentista("Dr. Carlos Henrique", "000.000.000-02", "(00) 90000-0002",
                         "CRO-MG 67890", "Ortodontia")
    db.cadastrar_dentista(dra_ana)
    db.cadastrar_dentista(dr_carlos)

    print("\n[2] CADASTRO DE PACIENTES")
    print("-" * 40)
    p1 = Paciente("Maria Silva", "000.000.000-11", "(00) 91111-0001", date(1990, 3, 15))
    p2 = Paciente("João Oliveira", "000.000.000-12", "(00) 91111-0002", date(1985, 7, 22))
    p3 = Paciente("Fernanda Costa", "000.000.000-13", "(00) 91111-0003", date(2000, 11, 10))
    p4 = Paciente("Lucas Mendes", "000.000.000-14", "(00) 91111-0004", date(1975, 1, 5))
    for p in (p1, p2, p3, p4):
        db.cadastrar_paciente(p)
    print("\n  Tentando cadastrar CPF repetido:")
    db.cadastrar_paciente(Paciente("Maria Duplicada", p1.cpf, "(00) 91111-9999", date(1990, 3, 15)))
    print("\n  Pacientes cadastrados:")
    db.listar_pacientes()

    print("\n[3] AGENDAMENTO DE CONSULTAS")
    print("-" * 40)
    c1 = Consulta(p1, dra_ana, hoje, "09:00", "Limpeza", 150.00)
    c2 = Consulta(p2, dra_ana, hoje, "10:00", "Restauração", 280.00)
    c3 = Consulta(p3, dr_carlos, hoje, "09:00", "Consulta Ortodôntica", 200.00)
    c4 = Consulta(p4, dra_ana, hoje, "09:00", "Extração", 350.00)   # conflito com c1
    c5 = Consulta(p1, dra_ana, amanha, "14:00", "Retorno", 100.00)
    c6 = Consulta(p4, dra_ana, hoje, "11:00", "Extração", 350.00)   # reagendamento de c4
    c7 = Consulta(p2, dr_carlos, amanha, "10:00", "Consulta Ortodôntica", 200.00)
    for c in (c1, c2, c3, c4, c5, c6, c7):
        db.agendar_consulta(c)

    print("\n[4] CONFIRMAÇÃO E CANCELAMENTO")
    print("-" * 40)
    for c in (c1, c2, c3, c6):
        db.confirmar_consulta(c)
    db.cancelar_consulta(c7)
    # c5 não foi confirmada: vai aparecer nos lembretes

    print("\n[5] VERIFICAÇÃO DE LEMBRETES")
    print("-" * 40)
    verificar_lembretes(db, amanha)

    print("\n[6] REALIZANDO CONSULTAS DE HOJE")
    print("-" * 40)
    print(f"  Consultas de {formatar_data(hoje)}:")
    for c in db.consultas_do_dia(hoje):
        print(c)
    print("\n  Realizando consultas confirmadas...")
    for c in (c1, c2, c3, c6):
        db.realizar_consulta(c)

    print("\n[7] FILA DE ESPERA")
    print("-" * 40)
    fila = FilaEspera()
    fila.entrar(p4)
    fila.entrar(p1)
    fila.entrar(p2)
    print("\n  Fila atual:")
    fila.mostrar()
    print("\n  Chamando próximo paciente:")
    fila.chamar_proximo()
    print(f"\n  Pacientes restantes na fila: {fila.tamanho()}")

    print("\n[8] CONTROLE DE ESTOQUE (FEFO)")
    print("-" * 40)
    estoque = EstoqueInsumos(db)
    estoque.adicionar("Luvas Nitrílicas", 100, hoje + timedelta(days=200))
    estoque.adicionar("Anestésico Lidocaína", 50, hoje + timedelta(days=15))   # vence logo
    estoque.adicionar("Anestésico Lidocaína", 40, hoje + timedelta(days=120))
    estoque.adicionar("Resina Composta", 30, hoje + timedelta(days=90))
    estoque.adicionar("Fio Dental", 200, hoje + timedelta(days=365))
    estoque.adicionar("Gaze Estéril", 60, hoje - timedelta(days=5))            # já vencido

    print("\n  Usando materiais (o lote que vence primeiro sai primeiro):")
    estoque.usar("Luvas Nitrílicas", 10)
    estoque.usar("Anestésico Lidocaína", 60)   # esgota o lote de 50 e pega 10 do outro
    estoque.usar("Cimento", 5)                 # material inexistente
    estoque.usar("Gaze Estéril", 5)            # lote vencido não pode ser usado

    print("\n  Estoque atual:")
    estoque.mostrar()
    estoque.verificar_vencimentos()

    print("\n[9] BUSCA POR CPF")
    print("-" * 40)
    paciente = db.buscar_paciente(p2.cpf)
    if paciente:
        print(f"  Paciente encontrado: {paciente.apresentar()}")
    else:
        print("  CPF não encontrado.")

    print("\n[10] RELATÓRIO GERENCIAL")
    gerar_relatorio(db)

    db.conn.close()


if __name__ == "__main__":
    main()
