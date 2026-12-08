# RadarLead — SQLite local (frutaria, marketing e TI)

Este pacote é um **patch local de desenvolvimento**, preparado em 07/12/2026
com base nos arquivos públicos da branch `main` de
`https://github.com/jdrmprofissional08-hue/RadarLead`.
O GitHub não aceitou a criação de uma branch pela integração. **Nada foi
alterado no repositório remoto.**

## Instalação (Windows / PyCharm)

1. Abra o projeto RadarLead no PyCharm e abra o terminal PowerShell **na raiz do projeto**.
2. Extraia este ZIP numa pasta qualquer, por exemplo `C:\Users\voce\Downloads\radarlead_sqlite_patch`.
3. No terminal do projeto execute (adapte o caminho):
   ```powershell
   python "C:\Users\voce\Downloads\radarlead_sqlite_patch\aplicar_patch.py"
   ```
4. Crie a base de teste **fictícia**:
   ```powershell
   python -m scripts.popular_sqlite_demo
   ```
5. Escolha o SQLite em vez do MySQL e inicie a API:
   ```powershell
   Remove-Item Env:RADARLEAD_MYSQL_URL -ErrorAction SilentlyContinue
   $env:RADARLEAD_SQLITE_PATH = "dados_local/radarlead_demo.sqlite3"
   $env:RADARLEAD_RAIO_KM = "20"  # alterar de acordo com os testes
   python -m src.api
   ```
6. Em outro terminal, inicie o frontend existente:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

## Testes

```powershell
python -m unittest discover -s tests -p "testes_*sqlite.py" -v
python -m unittest discover -s tests -p "testes_segmentos_principais.py" -v
```

Após cadastrar/abrir as três configurações de prospecção pré-semeadas, a
API lê as empresas cadastradas no SQLite, faz filtro de CNAE e de empresa ativa,
e usa o **mesmo** classificador do projeto (50% segmento, 25% porte, 25%
município), com limite geográfico de até 350 km. A função de pré-seleção é
uma consulta SQL verdadeira ao banco, não `resultadosSimulados.js`.

## Importante

- O MySQL continua como banco principal da disciplina; o SQLite é somente um
  ambiente de testes local para bases pequenas.
- O script só cria uma base nova. Não apaga um arquivo SQLite existente.
- Os CNPJs, empresas, coordenadas e nomes de teste são **inteiramente fictícios**.
  Os nomes não comprovam potencial comercial real nem capacidade de contratação.
- Perfis existentes são preservados no MySQL. Esta base usa uma empresa usuária
  fictícia com **três produtos/perfis** para demonstrar os três ramos.
- O sugestor de CNAEs também foi adaptado para os três segmentos de exemplo.
- O algoritmo continua classificando CNAEs explícitos. Uma futura evolução
  poderá oferecer CNAEs relacionados, hierarquia de afinidade comercial e notas
  de interesse baseadas em características comerciais verificáveis.
- A implementação carrega o estado em memória para validações e regrava as
  tabelas em cada alteração. Não é recomendada para milhões de empresas nem
  acesso simultâneo de vários processos.
- Ao voltar ao MySQL, remova `$env:RADARLEAD_SQLITE_PATH` e configure
  `RADARLEAD_MYSQL_URL` normalmente.
- O script de instalação cria `src/api/__main__.py.bak_sqlite` antes da alteração.
- Se o PyCharm iniciar pela configuração **Run/Debug**, confirme que a variável `RADARLEAD_MYSQL_URL` também não está definida nessa configuração.
