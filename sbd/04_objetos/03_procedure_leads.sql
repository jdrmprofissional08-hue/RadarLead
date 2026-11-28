-- OBJ-04 | Fila comercial de uma execução concluída.
DELIMITER $$
CREATE PROCEDURE sp_listar_leads_prioritarios(
    IN p_empresa_usuaria_id INT,
    IN p_prospeccao_id INT,
    IN p_pontuacao_minima DECIMAL(10, 4),
    IN p_limite INT
)
READS SQL DATA
SQL SECURITY INVOKER
BEGIN
    IF p_empresa_usuaria_id IS NULL OR p_empresa_usuaria_id <= 0
       OR p_prospeccao_id IS NULL OR p_prospeccao_id <= 0
       OR p_pontuacao_minima IS NULL OR p_pontuacao_minima NOT BETWEEN 0 AND 100
       OR p_limite IS NULL OR p_limite NOT BETWEEN 1 AND 100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Parametros invalidos para fila de leads';
    END IF;

    SELECT v.*
    FROM vw_lead_contexto AS v
    JOIN prospeccao AS p ON p.id = v.prospeccao_id
    WHERE v.empresa_usuaria_id = p_empresa_usuaria_id
      AND v.prospeccao_id = p_prospeccao_id
      AND p.status = 'concluida'
      AND v.status_contato = 'novo'
      AND v.pontuacao >= p_pontuacao_minima
    ORDER BY v.pontuacao DESC, v.cnpj
    LIMIT p_limite;
END$$
DELIMITER ;
