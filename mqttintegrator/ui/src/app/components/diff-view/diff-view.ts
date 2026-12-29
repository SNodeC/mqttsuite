import { MatButtonModule } from '@angular/material/button';
import { MappingService } from '../../shared/services/mapping.service';
import { Component, inject } from '@angular/core';
import { DiffService } from '../../shared/services/diff.service';
import { AsyncPipe } from '@angular/common';

@Component({
  selector: 'app-diff-view',
  imports: [AsyncPipe, MatButtonModule],
  templateUrl: './diff-view.html',
  styleUrl: './diff-view.scss'
})
export class DiffView {
  mapping = inject(MappingService);
  changes$ = inject(DiffService).changes$;
}
