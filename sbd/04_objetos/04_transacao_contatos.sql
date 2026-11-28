-- OBJ-05 | Workbench: execute cada bloco na mesma sessão.
-- Pré-condição: massa original da OBJ-02. Execute o bloco A uma vez.
-- Os filtros limitam a gravação aos registros sintéticos identificados na massa.

-- A. COMMIT: os dois leads da execução 9101 passam de novo para contatado.
-- Confirme uma linha afetada em cada UPDATE. Se algum falhar ou afetar
-- zero linhas, execute ROLLBACK na mesma sessão em vez de COMMIT.
START TRANSACTION;
UPDATE `lead`
SET status_contato = 'contatado'
WHERE prospeccao_id = 9101 AND cnpj = '92000001000154' AND status_contato = 'novo';
UPDATE `lead`
SET status_contato = 'contatado'
WHERE prospeccao_id = 9101 AND cnpj = '92000002000107' AND status_contato = 'novo';
COMMIT;

-- B. ROLLBACK: execute a primeira alteração e confira a mudança na sessão.
START TRANSACTION;
UPDATE `lead`
SET status_contato = 'contatado'
WHERE prospeccao_id = 9104 AND cnpj = '92000001000154' AND status_contato = 'novo';
SELECT status_contato FROM `lead`
WHERE prospeccao_id = 9104 AND cnpj = '92000001000154';

-- Execute este UPDATE isoladamente. Esperado: erro 1644 / SQLSTATE 45000.
UPDATE `lead`
SET status_contato = 'novo'
WHERE prospeccao_id = 9102 AND cnpj = '92000001000154' AND status_contato = 'contatado';

-- Execute explicitamente na mesma sessão após o erro.
ROLLBACK;

-- Em outra conexão: 9101 tem dois contatados; 9102 segue contatado; 9104 segue novo.
SELECT prospeccao_id, cnpj, status_contato
FROM `lead`
WHERE (prospeccao_id, cnpj) IN (
    (9101, '92000001000154'), (9101, '92000002000107'),
    (9102, '92000001000154'), (9104, '92000001000154')
)
ORDER BY prospeccao_id, cnpj;
