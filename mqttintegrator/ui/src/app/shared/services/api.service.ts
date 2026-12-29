import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, switchMap } from 'rxjs';
import { JsonRootConfig } from '../models/mapping-json.dto';
import { environment } from '../../../environments/environment';

interface Draft {
  id: string;
  draft_revision: number;
  base_revision: number;
  mapping: JsonRootConfig;
}

interface Deployment {
  revision: number;
  status: 'persist-ack' | 'deploy-ack';
  reload_mode: string;
  instances: number;
  subscribed: number;
  unsubscribed: number;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  private baseUrl = environment.apiBaseUrl;

  getConfig(): Observable<JsonRootConfig> {
    return this.http.get<JsonRootConfig>(`${this.baseUrl}/config`);
  }

  deploy(mapping: JsonRootConfig, activeRevision: number): Observable<Deployment> {
    const drafts = `${this.baseUrl}/drafts`;

    return this.http.post<Draft>(`${drafts}/create`, {}).pipe(
      switchMap(draft => {
        if (draft.base_revision !== activeRevision) {
          throw new Error('Active rules changed. Reload and reapply only reviewed edits.');
        }

        return this.http.post<Draft>(`${drafts}/replace`, {
          draft_id: draft.id,
          expected_draft_revision: draft.draft_revision,
          mapping,
        });
      }),
      switchMap(draft => this.http.post<Draft>(`${drafts}/validate`, {draft_id: draft.id}).pipe(
        switchMap(checked => {
          if (checked.draft_revision !== draft.draft_revision || checked.base_revision !== activeRevision) {
            throw new Error('Draft changed during review. Inspect the draft before trying again.');
          }

          return this.http.post<Deployment>(`${drafts}/deploy`, {
            draft_id: draft.id,
            expected_draft_revision: draft.draft_revision,
            expected_revision: activeRevision,
          });
        })
      ))
    );
  }
}
