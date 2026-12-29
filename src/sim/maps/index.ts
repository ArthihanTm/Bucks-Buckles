import type { MapId } from '../../config';
import type { MapDef } from './types';
import { home } from './home';
import { downtown } from './downtown';
import { smalltown } from './smalltown';
export const MAPS = { smalltown, downtown, home } as Record<MapId, MapDef>;
