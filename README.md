# Sistema de Gestão para Consultório Odontológico

Projeto de estudo em **Python** que simula a rotina de uma clínica odontológica: cadastro de pacientes e dentistas, agendamento de consultas, fila de espera, controle de estoque de insumos e relatório gerencial.

Desenvolvido durante o curso de Análise e Desenvolvimento de Sistemas para praticar orientação a objetos, estruturas de dados, banco de dados e estatística em um problema do dia a dia.

## Funcionalidades

- **Cadastro** de pacientes e dentistas, com bloqueio de CPF e CRO duplicados.
- **Agendamento de consultas** com detecção de conflito (o mesmo dentista não pode ter duas consultas no mesmo horário).
- **Status da consulta:** agendada, confirmada, realizada e cancelada.
- **Lembretes** para consultas do dia seguinte que ainda não foram confirmadas.
- **Fila de espera** (FIFO) para encaixe de pacientes.
- **Controle de estoque por lote (FEFO):** o lote que vence primeiro é o primeiro a ser usado, e lotes vencidos nunca são utilizados.
- **Alertas de validade** para materiais vencidos ou perto de vencer.
- **Relatório gerencial** com receita total, ticket médio, mediana, desvio padrão, procedimentos mais realizados e faixa etária dos pacientes.
- **Persistência em SQLite:** os dados ficam salvos em um arquivo de banco de dados.

## Conceitos aplicados

| Área | O que foi usado |
|---|---|
| Orientação a objetos | Classes, herança (`Pessoa` → `Paciente` e `Dentista`), encapsulamento |
| Estruturas de dados | Fila com `collections.deque`, contagem com `Counter` |
| Banco de dados | SQLite com tabelas relacionadas, chaves primárias e consultas SQL |
| Algoritmos | Verificação de conflito de horário, FEFO, ordenação |
| Estatística | Média, mediana e desvio padrão com o módulo `statistics` |

## Como rodar

Requisitos: Python 3.8 ou superior. Não é preciso instalar nenhuma biblioteca, pois o projeto usa só a biblioteca padrão.

```bash
git clone https://github.com/coelhomariele57-ctrl/Sistema-de-Gest-o-Cl-nica-Odontol-gica-.git
cd Sistema-de-Gest-o-Cl-nica-Odontol-gica-
python main.py
```

O programa executa uma demonstração completa e mostra cada etapa no terminal. A cada execução o banco de demonstração (`clinica_demo.db`) é recriado do zero. As datas da demonstração são calculadas a partir do dia atual.

## Exemplo de saída

```text
[3] AGENDAMENTO DE CONSULTAS
  OK: consulta agendada: Maria Silva em 06/12/2026 às 09:00.
  ERRO: conflito! Dra. Ana Paula já tem consulta em 06/12/2026 às 09:00.

[8] CONTROLE DE ESTOQUE (FEFO)
  - Usado: 60 un. de Anestésico Lidocaína. Restante: 30 un.
  ERRO: 'Gaze Estéril' não encontrado (ou todos os lotes vencidos).
```

Todos os nomes, CPFs e telefones usados na demonstração são fictícios.

## Estrutura do projeto

```text
.
├── main.py       # classes, banco de dados, algoritmos e demonstração
├── README.md
└── .gitignore
```

## Próximos passos

- [ ] Menu interativo no terminal para cadastrar e agendar sem editar o código.
- [ ] Separar o código em módulos (`models.py`, `database.py`, `relatorios.py`).
- [ ] Testes automatizados com `unittest` ou `pytest`.
- [ ] Interface web com Flask ou Django.
- [ ] Validação de CPF e de formato de horário.

## Autora

**Mariele Maia**, estudante de Análise e Desenvolvimento de Sistemas e de Administração.
GitHub: [coelhomariele57-ctrl](https://github.com/coelhomariele57-ctrl)
