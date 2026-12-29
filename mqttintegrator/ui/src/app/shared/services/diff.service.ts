import { inject, Injectable } from '@angular/core';
import { createTwoFilesPatch } from 'diff';
import { MappingService } from './mapping.service';
import { combineLatest, map } from 'rxjs';

@Injectable({ providedIn: 'root' })
export class DiffService {
  private mapping = inject(MappingService);

  readonly changes$ = combineLatest([this.mapping.integratorLive$, this.mapping.jsonPrettyStringExport$]).pipe(
    map(([active, candidate]) => createTwoFilesPatch(
      'Active on load', 'Local edits', JSON.stringify(active, null, 4), candidate ?? '', '', '', {context: Infinity}
    ))
  );
}
