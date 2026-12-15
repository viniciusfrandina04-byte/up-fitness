UP FITNESS BRASIL — PROJETO LOCAL PARA VS CODE

1) Instale Python 3.10 ou superior.
2) Extraia a pasta do ZIP.
3) Abra a pasta up_fitness_brasil no VS Code.
4) Abra o terminal do VS Code e execute:

   python -m venv .venv

   Windows PowerShell:
   .venv\Scripts\Activate.ps1

   Se o comando acima não funcionar, tente:
   .venv\Scripts\activate

5) Instale as dependências:

   pip install -r requirements.txt

6) Inicie o site:

   python app.py

7) Abra no navegador:
   http://127.0.0.1:5000

LOGIN INICIAL DO ADMINISTRADOR (somente para teste local):
E-mail: admin@upfitness.local
Senha: UpFitness@123

IMPORTANTE:
- Troque a senha inicial e a chave app.secret_key antes de publicar na internet.
- Este é um protótipo local inicial. O cadastro de matrícula salva solicitações no SQLite.
- A aprovação é feita no painel administrativo.
- O portal do aluno está preparado, mas a criação automática de conta após aprovação e
  o fluxo de pagamentos ainda precisam ser implementados em uma próxima etapa.
- Preços, endereço, WhatsApp, Instagram e demais dados ainda estão como provisórios.
- Não use dados reais sensíveis durante os testes locais.
