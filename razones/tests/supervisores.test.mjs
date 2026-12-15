import { test } from 'node:test';
import assert from 'node:assert/strict';
import { emparejarSupervisor, planCambios, filasDesdeTabla } from '../js/supervisores.js';

const LISTA = ['Alexander Pedraza', 'Darwin Suárez', 'Dilmer Castillo Peralta', 'Edwar Lozano', 'Jeisson Edelber Rivas Segovia',
  'Juan Pablo Forero', 'Oscar Pedrozo', 'William Reina'];

test('emparejarSupervisor reconoce nombres largos, cortos y sin tildes', () => {
  assert.equal(emparejarSupervisor('DARWIN ALBERTO SUAREZ GOMEZ', LISTA), 'Darwin Suárez');
  assert.equal(emparejarSupervisor('JEISSON RIVAS', LISTA), 'Jeisson Edelber Rivas Segovia');
  assert.equal(emparejarSupervisor('JEISSON EDELBER RIVAS SEGOVIA', LISTA), 'Jeisson Edelber Rivas Segovia');
  assert.equal(emparejarSupervisor('dilmer castillo', LISTA), 'Dilmer Castillo Peralta');
  assert.equal(emparejarSupervisor('JUAN PABLO FORERO CASTRO', LISTA), 'Juan Pablo Forero');
  assert.equal(emparejarSupervisor('DILMER', LISTA), 'Dilmer Castillo Peralta');
  assert.equal(emparejarSupervisor('FORMACION', LISTA), null);
  assert.equal(emparejarSupervisor('PEDRO PEREZ', LISTA), null);
  assert.equal(emparejarSupervisor('', LISTA), null);
});

test('filasDesdeTabla encuentra las columnas CEDULA y SUPERVISOR aunque tengan otro orden o tildes', () => {
  const tabla = [['NOMBRE', 'Cédula', 'CARPETA', 'Supervisor'], ['ROSELVER ACOSTA', '93.400.825', 'FTTH', 'EDWAR FERNANDO LOZANO DURAN'], ['', '', '', '']];
  assert.deepEqual(filasDesdeTabla(tabla), [{ cedula: '93400825', nombre: 'ROSELVER ACOSTA', supervisor: 'EDWAR FERNANDO LOZANO DURAN' }]);
  assert.throws(() => filasDesdeTabla([['NOMBRE', 'CARPETA']]), /CEDULA y SUPERVISOR/);
});

test('planCambios solo cambia técnicos registrados cuyo supervisor es distinto', () => {
  const tecnicos = [
    { cedula: '93400825', nombre: 'Roselver Acosta', supervisor_nombre: 'William Reina' },
    { cedula: '1110000002', nombre: 'Juan Salcedo', supervisor_nombre: 'Darwin Suárez' },
  ];
  const filas = [
    { cedula: '93400825', nombre: 'ROSELVER', supervisor: 'EDWAR FERNANDO LOZANO DURAN' },
    { cedula: '1110000002', nombre: 'JUAN', supervisor: 'DARWIN SUAREZ' },
    { cedula: '555555', nombre: 'NO REGISTRADO', supervisor: 'OSCAR PEDROZO' },
    { cedula: '93400825', nombre: 'ROSELVER', supervisor: 'EDWAR LOZANO' },
    { cedula: '1110000002', nombre: 'JUAN', supervisor: 'SUPERVISOR RARO' },
  ];
  const p = planCambios(filas, tecnicos, LISTA);
  assert.deepEqual(p.cambios, [{ cedula: '93400825', nombre: 'Roselver Acosta', de: 'William Reina', a: 'Edwar Lozano' }]);
  assert.equal(p.sinCambio, 1);
  assert.equal(p.noRegistrados, 1);
  assert.deepEqual(p.noReconocidos, ['SUPERVISOR RARO']);
});
