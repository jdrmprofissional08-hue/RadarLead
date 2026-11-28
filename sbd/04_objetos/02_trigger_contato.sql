-- OBJ-03 | Validação de atualizações diretas do contato comercial.
-- O repositório pode substituir os leads por DELETE + INSERT.
DELIMITER $$
CREATE TRIGGER trg_lead_validar_transicao_contato
BEFORE UPDATE ON `lead`
FOR EACH ROW
BEGIN
    IF NOT (
        NEW.status_contato <=> OLD.status_contato
        OR (OLD.status_contato = 'novo' AND NEW.status_contato IN ('contatado', 'descartado'))
        OR (OLD.status_contato = 'contatado' AND NEW.status_contato IN ('convertido', 'descartado'))
    ) OR NEW.status_contato IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Transicao de status_contato invalida';
    END IF;
END$$
DELIMITER ;
