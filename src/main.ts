import './ui/style.css';
import { initPhysics } from './sim/phys';
import { loadModels } from './render/models';
import { Game } from './game/game';

const L = document.getElementById('laden')!, bar = L.querySelector<HTMLElement>('.g')!, msg = L.querySelector('p')!;
async function main() {
  const q = new URLSearchParams(location.search); bar.style.width = '8%';
  await Promise.all([initPhysics(), loadModels(import.meta.env.BASE_URL, (f) => (bar.style.width = `${10 + f * 80}%`)), document.fonts.load('20px Chango'), document.fonts.load('700 20px Bricolage')]);
  const g = new Game(document.getElementById('bild') as HTMLCanvasElement, document.getElementById('ui')!, q); (window as unknown as { spiel: Game }).spiel = g; g.boot(); bar.style.width = '100%'; L.style.opacity = '0'; L.style.pointerEvents = 'none'; setTimeout(() => L.remove(), 400); document.documentElement.dataset.bereit = '1';
}
main().catch((e) => { console.error(e); msg.textContent = 'Das Spiel konnte nicht starten. Es braucht einen Browser mit WebGL 2. Lade die Seite neu oder versuche es in einem aktuellen Chrome, Firefox oder Safari.'; });
