import { inject, Injectable } from '@angular/core';
import { BehaviorSubject, combineLatest, filter, finalize, map, Observable, startWith, switchMap } from 'rxjs';
import { ConnectionUI, IntegratorUI, SubscriptionUI, TopicLevelUI } from '../models/mapping-model';
import { JsonRootConfig } from '../models/mapping-json.dto';
import { JsonRootConfigLoose, MappingAdapter } from '../adapter/mapping-adapter';
import { createTopicId } from '../utils/id.util';
import { MatSnackBar } from '@angular/material/snack-bar';
import { ActivatedRoute, NavigationEnd, Router } from '@angular/router';
import { ApiService } from './api.service';

@Injectable({ providedIn: 'root' })
export class MappingService {
  private readonly _router = inject(Router)
  private readonly _route = inject(ActivatedRoute);
  private readonly _apiService = inject(ApiService);
  private snackbar = inject(MatSnackBar)

  private readonly _integrator$ = new BehaviorSubject<IntegratorUI | null>(null);
  private readonly _integratorLive$ = new BehaviorSubject<JsonRootConfig | null>(null);
  private readonly _jsonPrettyStringExport$ = new BehaviorSubject<string | null>(null);
  private readonly _activeTopicId$ = new BehaviorSubject<string | null>(null);
  private readonly _dirty$ = new BehaviorSubject<boolean>(false);
  private readonly _isDeploying$ = new BehaviorSubject<boolean>(false);
  readonly integrator$: Observable<IntegratorUI | null> = this._integrator$.asObservable();
  readonly integratorLive$: Observable<JsonRootConfig | null> = this._integratorLive$.asObservable();
  readonly jsonPrettyStringExport$: Observable<string | null> = this._jsonPrettyStringExport$.asObservable();
  readonly activeTopicId$: Observable<string | null> = this._activeTopicId$.asObservable();
  readonly dirty$: Observable<boolean> = this._dirty$.asObservable();
  readonly isDeploying$: Observable<boolean> = this._isDeploying$.asObservable();



  constructor() {
    const routeId$ = this._router.events.pipe(
      filter(e => e instanceof NavigationEnd),
      startWith(null),
      map(() => this.getDeepestChild(this._route)),
      switchMap(r => r.paramMap),
      map(pm => pm.get('id')),
    );
    combineLatest([routeId$, this.integrator$]).subscribe(([id, integrator]) => {
      this._activeTopicId$.next(id);

      if (!id) return;          // /config, /, etc.
      if (!integrator) return;  // not loaded yet

      if (!this.getTopicLevelById(id)) {
        this._router.navigate(['']);
      }
    });

    this._apiService.getConfig().subscribe({
      next: result => {
        try {
          this.setIntegrator(MappingAdapter.fromJson(result));
          this._integratorLive$.next(result);
        } catch {
          this.snackbar.open('This editor cannot preserve every field. Keep the original file and use a named API draft.', 'Close');
        }
      },
      error: () => this.snackbar.open('Cannot load the active configuration. Check your connection and sign in again.', 'Close')
    });
  }

  setIntegrator(integrator: IntegratorUI): void {
    this._integrator$.next(integrator);
    this._jsonPrettyStringExport$.next(this.exportAsPrettyJsonString());
  }

  reset(): void {
    this._integrator$.next(this.createEmptyIntegrator());
  }

  createNewIntegrator(client_id: string): void {
    const integrator = this.createEmptyIntegrator();
    integrator.connection.clientId = client_id;
    this.setIntegrator(integrator);
  }

  // -------------------------
  // QUERIES
  // -------------------------

  getTopicLevelById(id: string): TopicLevelUI | null {
    const integrator = this._integrator$.value;
    if (!integrator) return null;

    const find = (nodes: TopicLevelUI[]): TopicLevelUI | null => {
      for (const node of nodes) {
        if (node.id === id) return node;

        const foundInChildren = find(node.children);
        if (foundInChildren) return foundInChildren;
      }
      return null;
    };

    return find(integrator.mapping.topicLevels);
  }

  // -------------------------
  // COMMANDS
  // -------------------------

  setDiscoverPrefix(value: string): void {
    this.updateIntegrator(curr => ({
      ...curr,
      discoverPrefix: value,
    }));
  }

  patchConnection(patch: ConnectionUI): void {
    this.updateIntegrator(curr => ({
      ...curr,
      connection: { ...curr.connection, ...patch },
    }),
    );
  }

  addRootTopicLevel(name = 'new-level'): TopicLevelUI {
    const node = this.createTopicLevel(name);

    this.updateIntegrator(curr => ({
      ...curr,
      mapping: {
        ...curr.mapping,
        topicLevels: [...curr.mapping.topicLevels, node],
      },
    }));

    return node;
  }

  addChildTopicLevel(parentId: string, name = 'new-level'): TopicLevelUI {
    const child = this.createTopicLevel(name);

    const addChild = (nodes: TopicLevelUI[]): TopicLevelUI[] =>
      nodes.map(node => {
        if (node.id === parentId) {
          return {
            ...node,
            children: [...node.children, child],
          };
        }
        return { ...node, children: addChild(node.children) };
      });

    this.updateIntegrator(curr => ({
      ...curr,
      mapping: {
        ...curr.mapping,
        topicLevels: addChild(curr.mapping.topicLevels),
      },
    }));

    return child;
  }

  renameTopicLevel(id: string, newName: string): void {
    const name = newName.trim();
    const rename = (nodes: TopicLevelUI[]): TopicLevelUI[] =>
      nodes.map(node => {
        if (node.id === id) {
          return { ...node, name };
        }
        return { ...node, children: rename(node.children) };
      });

    this.updateIntegrator(curr => ({
      ...curr,
      mapping: {
        ...curr.mapping,
        topicLevels: rename(curr.mapping.topicLevels),
      },
    }));
  }

  removeTopicLevel(id: string): void {
    const remove = (nodes: TopicLevelUI[]): TopicLevelUI[] =>
      nodes
        .filter(node => node.id !== id)
        .map(node => ({
          ...node,
          children: remove(node.children),
        }));

    this.updateIntegrator(curr => ({
      ...curr,
      mapping: {
        ...curr.mapping,
        topicLevels: remove(curr.mapping.topicLevels),
      },
    }));

    if (!this.topicIdExists(id)) this._router.navigate(['']);
  }

  patchTopicLevel(id: TopicLevelUI['id'], patchData: Partial<TopicLevelUI>): void {
    const patch = (nodes: TopicLevelUI[]): TopicLevelUI[] =>
      nodes.map(node => {
        if (node.id === id) {
          return {
            ...node,
            ...patchData,
            // prevent accidental child replacement unless explicitly passed
            children: patchData.children ?? node.children,
          };
        }

        return {
          ...node,
          children: patch(node.children),
        };
      });

    this.updateIntegrator(curr => ({
      ...curr,
      mapping: {
        ...curr.mapping,
        topicLevels: patch(curr.mapping.topicLevels),
      },
    }));
  }

  private updateIntegrator(
    updater: (current: IntegratorUI) => IntegratorUI,
    options: { markDirty?: boolean } = { markDirty: true }
  ): void {
    const curr = this._integrator$.value;
    if (!curr) return;

    const next = updater(curr);

    // If nothing changed, don't spam streams or mark dirty
    if (next === curr) return;

    if (options.markDirty) {
      this._dirty$.next(true);
    }

    this.setIntegrator(next);
  }

  private createTopicLevel(name: string): TopicLevelUI {
    return { id: createTopicId(), name, children: [], subscription: null };
  }

  private createEmptyIntegrator(): IntegratorUI {
    return {
      discoverPrefix: '',
      connection: {
        keepAlive: 60,
        clientId: 'new_client',
        cleanSession: true,
        willTopic: '',
        willMessage: '',
        willQos: 0,
        willRetain: false,
        username: '',
        password: '',
      },
      mapping: { plugins: [], topicLevels: [] },
    };
  }

  private exportAsJsonDto(loose?: false): JsonRootConfig | null;
  private exportAsJsonDto(loose?: true): JsonRootConfigLoose | null;
  private exportAsJsonDto(loose = false): JsonRootConfig | JsonRootConfigLoose | null {
    const integrator = this._integrator$.value;
    if (!integrator) return null;
    return loose ? MappingAdapter.toJsonLoose(integrator) : MappingAdapter.toJsonStrict(integrator);
  }

  exportAsPrettyJsonString(pretty = true): string | null {
    const dto = this.exportAsJsonDto(true);
    if (!dto) return null;
    return JSON.stringify(dto, null, pretty ? 4 : 0);
  }

  deployIntegrator(): void {
    const integrator = this._integrator$.value;
    const active = this._integratorLive$.value;
    if (integrator && active && !this._isDeploying$.value) {
      try {
        const candidate = MappingAdapter.toJsonStrict(integrator);
        const revision = Number(active.meta?.['revision'] ?? 0);

        this._isDeploying$.next(true);
        this._apiService.deploy(candidate, revision).pipe(
          switchMap(result => this._apiService.getConfig().pipe(map(current => ({result, current})))),
          finalize(() => this._isDeploying$.next(false))
        ).subscribe({
          next: ({result, current}) => {
            const saved = result.status === 'persist-ack' ? 'Saved to file.' : 'Memory only. Restart will lose these changes.';
            this.snackbar.open(
              `Active revision ${result.revision}. ${saved} ${result.reload_mode} on ${result.instances} clients. ` +
              `Requested ${result.subscribed} subscriptions and ${result.unsubscribed} removals. Check grants and send a fresh sample.`, 'Close'
            );

            if (current.meta?.['revision'] === result.revision) {
              this._integratorLive$.next(current);
              const local = this._integrator$.value;
              if (local) {
                this.setIntegrator({...local, meta: current.meta});
                this._dirty$.next(local !== integrator);
              }
            } else {
              this.snackbar.open('Active rules changed after deployment. Reload before preparing another change.', 'Close');
            }
          },
          error: error => {
            const reason = error.status === 412
              ? 'Another writer changed this mapping. Compare the active revision and draft before reapplying your edits.'
              : 'Deployment could not be confirmed. Check active rules, draft history and file access before retrying.';
            this.snackbar.open(reason, 'Close');
          }
        });
      } catch {
        this.snackbar.open('Check that each topic has a subscription or a child with a rule.', 'Close');
      }
    }
  }

  private getDeepestChild(ar: ActivatedRoute): ActivatedRoute {
    let curr = ar;
    while (curr.firstChild) curr = curr.firstChild;
    return curr;
  }

  private topicIdExists(id: string | null): boolean {
    if (!id) return false;
    return this.getTopicLevelById(id) !== null;
  }
}
