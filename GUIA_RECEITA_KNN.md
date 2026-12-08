# RadarLead — Receita Federal + BrasilAPI + SQLite + KNN

Pacote preparado para a **cópia local** do RadarLead que já recebeu o patch SQLite de testes.
Não substitui MySQL, não baixa a base nacional dentro do ZIP e não usa empresas fictícias.

## O que faz

- Faz download direto de `https://arquivos.receitafederal.gov.br/dados/cnpj/dados_abertos_cnpj/AAAA-MM/`;
- Lê ZIPs oficiais em **streaming**, sem extrair os arquivos inteiros;
- Filtra estabelecimentos **ativos** (situação 02), nas UFs desejadas e com CNAEs compradores dos segmentos frutaria, marketing e TI;
- Resolve município RF (4 dígitos) → nome via `Municipios.zip` → IBGE (7 dígitos) via catálogo `frontend/src/data/municipios.json`;
- Importa raiz da empresa (razão social, porte, capital) ao varrer `Empresas0..9.zip`;
- Armazena somente dados cadastrais necessários em SQLite próprio com índices;
- A API usa `FonteEmpresasReais` já existente, que consulta poucos CEPs conhecidos na BrasilAPI V2 e usa município/centroide como fallback;
- Com histórico **verdadeiro de conversão**, ativa o `RecomendadorKNN` ou `RecomendadorHibrido` já existentes.

## Passo 1 — instalar o patch no PyCharm

Abra terminal PowerShell na **raiz do RadarLead** (com `.venv` ativo), extraia o ZIP e execute:

```powershell
python "C:\CAMINHO\radarlead_receita_patch\aplicar_patch_receita.py"
```

O instalador exige o SQLite instalado anteriormente e cria backups `.bak_receita` antes de modificar `src/api/__main__.py` e `src/Recomendadores/hibrido.py`.

## Passo 2 — conhecer o mês disponível

```powershell
python -m scripts.receita_importar listar --mes auto
```

Se o índice do site da Receita não estiver acessível, informe uma competência **realmente disponível**, por exemplo `--mes 2026-11` (exemplo ilustrativo; não presumir mês disponível).

**IMPORTANTE SOBRE ESPAÇO:** o cadastro nacional completo tem muitos gigabytes compactados. Garanta espaço no disco antes do download. A opção `--partes 0` é útil para começar a validar o importador, mas é amostra incompleta (não contempla todas as empresas de Goiás).

## Passo 3 — download e importação dos ZIPs da Receita

Para começar com **apenas a parte 0** e validar o formato:

```powershell
python -m scripts.receita_importar importar --mes 2026-11 --baixar --partes 0 --ufs GO
```

Quando estiver funcionando, importe o conjunto completo **no mesmo banco e competência**:

```powershell
python -m scripts.receita_importar importar --mes 2026-11 --baixar --ufs GO
```

As partes já importadas são puladas; as que faltam são processadas. O importador pode reprocessar os arquivos Empresas para associar razão social/porte a estabelecimentos.

`--mes auto` tenta identificar a última pasta publicada no servidor. Para outras regiões: `--ufs GO,MG,DF`. Para outra competência, use também outro `--banco`, para não misturar cargas.

**Por que baixar o arquivo inteiro de Estabelecimentos se só queremos Goiás?** Os ZIPs publicados pela Receita não são arquivos separados por UF, e não há endpoint público oficial de busca por segmentos. O filtro ocorre durante a leitura, antes de inserir no SQLite.

### Opcional — preencher CNPJs cujo nome não veio da Receita

Quando um estabelecimento for importado sem correspondência no arquivo Empresas (por exemplo, importação parcial), complemente **somente registros faltantes** com até 10 chamadas da BrasilAPI, com intervalo entre consultas:

```powershell
python -m scripts.completar_brasilapi --limite 10 --intervalo 2
```

O script interrompe em HTTP 403 ou 429; não tenta contornar bloqueios. A origem do nome fica marcada como `BRASILAPI`.

## Passo 4 — iniciar API com cadastro real

Não use o banco `radarlead_demo.sqlite3`, que tem os CNPJs fictícios. Escolha um novo banco de perfis.

```powershell
Remove-Item Env:RADARLEAD_MYSQL_URL -ErrorAction SilentlyContinue
$env:RADARLEAD_SQLITE_PATH = "dados_local/radarlead_perfis_reais.sqlite3"
$env:RADARLEAD_RECEITA_SQLITE_PATH = "dados_local/receita_real.sqlite3"
$env:RADARLEAD_MODELO = "hibrido"
$env:RADARLEAD_HISTORICO_CSV = "dados_local/historico_conversoes.csv"
$env:RADARLEAD_FORNECEDOR_LAT = "-18.1661"
$env:RADARLEAD_FORNECEDOR_LON = "-47.9444"
$env:RADARLEAD_RAIO_KM = "30"
python -m src.api
```

Esse exemplo configura origem **Catalão-GO**, mas também é possível escolher outro município na interface do RadarLead. O sistema usa até 15 consultas de CEP por execução da fonte existente, com cache, e substitui coordenadas não disponíveis pelo centroide municipal (aproximação, não localização exata). O algoritmo original tem limite de 350 km.

O banco de perfis novo **não tem produtos e perfis pré-cadastrados**. Cadastre no frontend a empresa usuária, produto e um perfil com CNAEs dos CLIENTES desejados. Ex.: frutaria usa `5611201`, `5611203`, `5510801`, e não `4724500` (CNAE da própria frutaria).

## Passo 5 — modelo KNN treinado com casos comerciais reais

O dado cadastral da Receita **não** diz quem comprou um produto. Não é cientificamente válido atribuir rótulos `converteu=true` a restaurantes fictícios só para ativar o KNN.

Após realizar uma prospecção e acompanhar um lead, registre o resultado real:

```powershell
python -m scripts.registrar_conversao --cnpj 00000000000000 --segmento frutaria --converteu sim
python -m scripts.registrar_conversao --cnpj 00000000000000 --segmento frutaria --converteu nao
```

(Substitua o CNPJ de exemplo por um CNPJ realmente importado; **não** registre os dois resultados para a mesma oportunidade.)

- `RADARLEAD_MODELO=conteudo`: usa classificação atual (CNAE, porte, município).
- `RADARLEAD_MODELO=hibrido`: 70% conteúdo + 30% KNN **quando houver histórico do segmento**. Sem histórico, explica que o KNN não foi aplicado.
- `RADARLEAD_MODELO=knn`: exige pelo menos `RADARLEAD_KNN_K` exemplos rotulados (padrão 3) do segmento. Não inventa histórico.

A pontuação do KNN é frequência de conversões entre vizinhos históricos (não uma probabilidade calibrada). Não use rótulos de outros segmentos para treinar um perfil.

## Testes e inspeção

```powershell
python -m unittest discover -s tests -p 'testes_receita_importacao.py' -v
python -c "import sqlite3; c=sqlite3.connect('dados_local/receita_real.sqlite3'); print('Empresas reais:', c.execute('SELECT COUNT(*) FROM empresa_receita WHERE razao_social IS NOT NULL').fetchone()[0])"
```

Abrir o arquivo `.sqlite3` no PyCharm como texto mostra caracteres ilegíveis; use ferramenta de banco SQLite.

## Limitações

- Os arquivos da Receita não incluem latitude/longitude exatas; o serviço de CEP V2 pode não retornar coordenadas.
- Os dados cadastrais não comprovam demanda nem contrato comercial.
- Incluir só empresas previamente classificadas por CNAEs alvo limita o escopo: outros CNAEs requerem outra importação.
- O RadarLead atual assume CNPJ **numérico** de 14 caracteres; registros alfanuméricos futuros exigirão adequação do domínio.
- Se a Receita mudar o layout ou bloquear download, a importação dá erro; não substituímos por dados inventados.
- Os ZIPs contêm cadastro aberto, mas isso não é licença para abuso da BrasilAPI, que orienta contra crawling. O script consulta apenas CEPs conhecidos e em volume limitado.
- Para produtividade em milhões de estabelecimentos, o uso de SQLite continua localizado e consultas pré-filtradas devem ser avaliadas contra MySQL/PostgreSQL.
