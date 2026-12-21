// Reducción de fotos en el celular y validación del soporte.
import { planDeReduccion } from './logica.js?v=20261221a';

export const MAX_FOTO = 150000;     // bytes por imagen subida
export const MAX_AUDIO = 2 * 1024 * 1024;
const CALIDADES = [0.8, 0.7, 0.6, 0.5, 0.4];
const AUDIO_EXT = { m4a: 'audio/mp4', mp4: 'audio/mp4', mp3: 'audio/mpeg', ogg: 'audio/ogg', opus: 'audio/ogg',
  aac: 'audio/aac', amr: 'audio/amr', '3gp': 'audio/3gpp', wav: 'audio/wav', webm: 'audio/webm' };

// Prueba calidades de mayor a menor y devuelve la primera que da un archivo <= max.
export async function calidadesJPEG(bytesPorCalidad, max = MAX_FOTO) {
  for (const q of CALIDADES) if (await bytesPorCalidad(q) <= max) return q;
  throw new Error('La foto es muy pesada. Toma la foto otra vez o recórtala.');
}

export function mimeAudio(file) {
  if (file.type?.startsWith('audio/')) return file.type;
  const ext = String(file.name || '').split('.').pop().toLowerCase();
  return AUDIO_EXT[ext] || null;
}

export function tipoSoporte(file) {
  if (file.type?.startsWith('image/')) return 'imagen';
  if (mimeAudio(file)) {
    if (file.size > MAX_AUDIO) throw new Error('La grabación pesa más de 2 MB. Envía una más corta.');
    return 'audio';
  }
  throw new Error('El soporte debe ser una imagen o un audio.');
}

// Solo navegador: lee la imagen, la reduce a 1024 px y la comprime a JPEG <= 150 KB.
export async function reducirImagen(file) {
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const { ancho, alto } = planDeReduccion(bmp.width, bmp.height);
  const lienzo = document.createElement('canvas');
  lienzo.width = ancho; lienzo.height = alto;
  lienzo.getContext('2d').drawImage(bmp, 0, 0, ancho, alto);
  const blobs = {};
  const aBlob = q => new Promise(ok => lienzo.toBlob(b => ok(b), 'image/jpeg', q));
  const q = await calidadesJPEG(async q => (blobs[q] = await aBlob(q)).size);
  return blobs[q];
}
