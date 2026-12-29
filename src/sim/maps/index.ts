import type { MapId } from '../../config';
import type { MapDef } from './types';
import { home } from './home';
import { smalltown } from './smalltown';
export const MAPS = { smalltown, home } as Record<MapId, MapDef>;
