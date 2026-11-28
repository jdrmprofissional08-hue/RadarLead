import { expect, it } from 'vitest'
import { formatarCnpj } from '../src/utils/empresaUsuaria.js'

it.each([
  ['', ''], ['0', '0'], ['01', '01'], ['012', '01.2'], ['01234', '01.234'],
  ['012345', '01.234.5'], ['01234567', '01.234.567'], ['012345670', '01.234.567/0'],
  ['012345670001', '01.234.567/0001'], ['0123456700019', '01.234.567/0001-9'],
  ['01234567000195', '01.234.567/0001-95'], ['01.234.567/0001-95', '01.234.567/0001-95'],
])('formata %j como %j sem perder dígitos e mantém o resultado idempotente', (entrada, esperado) => {
  expect(formatarCnpj(entrada)).toBe(esperado)
  expect(formatarCnpj(esperado)).toBe(esperado)
})

it.each([
  '01234567000195A', '012345670001951', 'CNPJ: 01234567000195', '01234567_000195', '01234567 000195',
])('preserva a entrada inválida %j para a validação cadastral', (entrada) => {
  expect(formatarCnpj(entrada)).toBe(entrada)
})
