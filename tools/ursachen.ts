// Zeigt Hindernisse, für die es noch keinen eigenen Namen in der Abrechnung gibt
import { MAPS } from '../src/sim/maps';
import { cause } from '../src/ui/texts';
for (const m of Object.values(MAPS)) console.log(m.id, [...new Set(m.obstacles.map((o) => o.id))].filter((i) => cause(i).name === 'Ein Hindernis').join(' ') || 'alle benannt');
