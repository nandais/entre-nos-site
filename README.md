# Entre Nós — Hackathon IFPI

## Estrutura
- `app.py`: rotas, anonimato temporário, fila, chat, moderação, SQLite, exclusão e avaliação.
- `requirements.txt`: Flask.
- `templates/`: páginas HTML.
- `static/style.css`: estilos.
- `entre_nos.db`: criado automaticamente ao executar.

## Executar no Codespaces
```bash
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Abra a porta 5000 em Ports. O Codespace e o servidor devem permanecer ativos para outra pessoa acessar.

## Requisitos
Anonimato por token UUID sem formulário de dados pessoais; papéis Estudante/Ouvinte; fila de pareamento; mensagens atualizadas por consulta periódica; filtro demonstrativo de ofensas; alerta para expressões de risco com CVV 188 e cvv.org.br; SQLite e exclusão em cascata ao encerrar; limpeza automática de sessões inativas após 12 horas; avaliação anônima opcional.

## Limites de segurança
Protótipo acadêmico, não serviço clínico nem canal de emergência. O filtro de palavras-chave é limitado e pode falhar. Token temporário não significa anonimato absoluto na internet, pois a hospedagem pode processar metadados. Use apenas dados fictícios na demonstração. Antes de uso público, implemente HTTPS, chave secreta forte, revisão especializada do protocolo de risco, proteção contra abuso e política de privacidade.
