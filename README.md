# Entre Nós — MVP do Hackathon IFPI

Aplicação web em Python/Flask para um protótipo de rede anônima de apoio emocional entre estudantes.

## O que já está implementado

- Entrada como **Estudante** (busca acolhimento) ou **Ouvinte** (oferece apoio).
- Identificador temporário aleatório com `uuid`; não há campos de nome, e-mail ou matrícula.
- Fila simples: o ouvinte entra no atendimento que está aguardando há mais tempo.
- Chat com atualização automática de mensagens.
- Filtro básico que bloqueia alguns termos ofensivos.
- Detecção de algumas expressões associadas a risco e exibição de orientação com CVV 188 e chat em cvv.org.br.
- Banco SQLite local e exclusão do atendimento e de suas mensagens ao encerrar.

## Como executar no GitHub Codespaces

Abra o terminal na pasta do projeto e execute:

```bash
pip install -r requirements.txt
python app.py
```

Depois, abra a porta **5000** na aba *Ports* do Codespaces e acesse o endereço encaminhado.

## Como testar o pareamento

1. Abra a aplicação em uma janela/aba e escolha **Buscar acolhimento**.
2. Abra o mesmo endereço em uma segunda janela anônima ou outro navegador.
3. Na segunda janela, escolha **Ser ouvinte**.
4. Envie mensagens nos dois lados.
5. Encerre a conversa para excluir o atendimento e o histórico.

> Para o teste com duas pessoas, use dois navegadores/sessões diferentes. Uma mesma sessão do navegador representa um único participante.

## Estrutura

```text
entre_nos/
├── app.py
├── requirements.txt
└── README.md
```

## Observações importantes sobre segurança e privacidade

Este é um **MVP acadêmico**, não um serviço clínico nem um canal de emergência. O filtro por palavras-chave é limitado: pode não reconhecer todas as situações de risco e pode sinalizar mensagens indevidamente. A equipe deve testar e explicar essa limitação na apresentação.

O identificador aleatório evita pedir dados pessoais, mas não equivale a anonimato absoluto na internet: a hospedagem pode registrar metadados técnicos. O SQLite fica no ambiente em que o app é executado. Para uma demonstração real, use apenas dados fictícios e não publique relatos pessoais.

Antes de disponibilizar publicamente, configure uma `SECRET_KEY` forte, HTTPS, controles contra abuso e uma política de retenção adequada. O protótipo não deve ser apresentado como substituto de psicólogos, serviços de saúde ou emergência.

## Relação com os critérios do desafio

- **Funcionalidade (30%)**: fluxo de estudante, ouvinte, pareamento e chat.
- **Privacidade e dados (25%)**: não solicita identidade e apaga as mensagens ao encerrar.
- **Moderação e ética (25%)**: bloqueio simples de ofensas e alerta com contato do CVV.
- **Código e apresentação (20%)**: projeto concentrado em `app.py`, com instruções de execução neste README.
