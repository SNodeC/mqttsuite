import {
    JsonRootConfig,
    JsonTopicNode,
    JsonTopicLevelUnion,
    JsonSubscription,
    JsonMappingUnion,
    JsonStaticMapping,
    JsonMessageMappingUnion,
    JsonMappingEntry,
    JsonMessageMapping,
} from '../models/mapping-json.dto';

import {
    IntegratorUI,
    ConnectionUI,
    TopicLevelUI,
    SubscriptionUI,
    StaticMappingUI,
    ValueTemplateMappingUI,
    MessageMappingUI,
    QoS,
} from '../models/mapping-model';
import { createTopicId } from '../utils/id.util';


export interface JsonTopicNodeLoose {
    name: string;
    subscription?: JsonSubscription;
    topic_level?: JsonTopicLevelUnion;
}

export type JsonTopicLevelUnionLoose = JsonTopicNodeLoose | JsonTopicNodeLoose[];

export type JsonMappingLoose =
    Omit<JsonRootConfig["mapping"], "topic_level"> & {
        topic_level: JsonTopicLevelUnionLoose;
    };


export type JsonRootConfigLoose =
  Omit<JsonRootConfig, "mapping"> & {
    mapping: JsonMappingLoose;
  };

export class MappingAdapter {

    /* ============================================================
       ROOT
       ============================================================ */

    static fromJson(json: JsonRootConfig): IntegratorUI {
        const result = {
            meta: json.meta,
            discoverPrefix: json.discover_prefix ?? '',
            connection: this.connectionFromJson(json.connection),
            mapping: {
                plugins: json.mapping.plugins ?? [],
                topicLevels: this.topicUnionToArray(json.mapping.topic_level)
                    .map((node) => this.topicNodeFromJson(node)),
            }
        };

        // Single rules and levels can use either an object or a one-element array.
        // Refuse to open any other input that cannot survive a round trip.
        this.verifyFields(json, this.toJsonLoose(result));

        return result;
    }

    private static verifyFields(input: unknown, output: unknown): void {
        const original = Array.isArray(input) && input.length === 1 ? input[0] : input;
        const saved = Array.isArray(output) && output.length === 1 ? output[0] : output;

        if (original && typeof original === 'object' && saved && typeof saved === 'object') {
            for (const [field, value] of Object.entries(original)) {
                this.verifyFields(value, (saved as Record<string, unknown>)[field]);
            }
        } else if (original !== saved || (typeof original === 'number' && Number.isInteger(original) && !Number.isSafeInteger(original))) {
            throw new Error('Unsupported mapping data. Keep the original file and use a named API draft.');
        }
    }

    static toJsonStrict(model: IntegratorUI): JsonRootConfig {
        return {
            meta: model.meta,
            discover_prefix: model.discoverPrefix ?? "",
            connection: this.connectionToJson(model.connection),
            mapping: {
                plugins: model.mapping?.plugins ?? [],
                topic_level: (model.mapping?.topicLevels ?? []).map(n => this.topicNodeToJson(n, true)),
            },
        };
    }

    static toJsonLoose(model: IntegratorUI): JsonRootConfigLoose {
        return {
            meta: model.meta,
            discover_prefix: model.discoverPrefix ?? "",
            connection: this.connectionToJson(model.connection),
            mapping: {
                plugins: model.mapping?.plugins ?? [],
                topic_level: (model.mapping?.topicLevels ?? []).map(n => this.topicNodeToJson(n, false)),
            },
        };
    }



    /* ============================================================
       CONNECTION
       ============================================================ */

    private static connectionFromJson(json: JsonRootConfig['connection']): ConnectionUI {
        return {
            keepAlive: json?.keep_alive ?? 60,
            clientId: json?.client_id ?? '',
            cleanSession: json?.clean_session ?? true,
            willTopic: json?.will_topic ?? '',
            willMessage: json?.will_message ?? '',
            willQos: (json?.will_qos ?? 0) as QoS,
            willRetain: json?.will_retain ?? false,
            username: json?.username ?? '',
            password: json?.password ?? '',
        };
    }

    static connectionToJson(
        conn: IntegratorUI["connection"]
    ): JsonRootConfig["connection"] {
        return {
            keep_alive: conn.keepAlive ?? 60,
            client_id: conn.clientId ?? "",
            clean_session: conn.cleanSession ?? true,
            will_topic: conn.willTopic ?? "",
            will_message: conn.willMessage ?? "",
            will_qos: conn.willQos ?? 0,
            will_retain: conn.willRetain ?? false,
            username: conn.username ?? "",
            password: conn.password ?? "",
        };

    }

    /* ============================================================
       TOPIC TREE
       ============================================================ */

    private static topicNodeFromJson(node: JsonTopicNode): TopicLevelUI {

        const children = this.topicUnionToArray(node.topic_level);

        return {
            id: createTopicId(),               // ✅ random stable ID
            name: node.name,
            children: children.map(child => this.topicNodeFromJson(child)),
            subscription: node.subscription ? this.subscriptionFromJson(node.subscription) : null,
        };
    }


    private static topicNodeToJson(node: TopicLevelUI, strict: true): JsonTopicNode;
    private static topicNodeToJson(node: TopicLevelUI, strict: false): JsonTopicNodeLoose;
    private static topicNodeToJson(node: TopicLevelUI, strict: boolean): JsonTopicNode | JsonTopicNodeLoose;
    private static topicNodeToJson(node: TopicLevelUI, strict: boolean): JsonTopicNode | JsonTopicNodeLoose {
        const name = node.name ?? "";

        const hasChildren = !!node.children?.length;
        const hasSub = !!node.subscription;

        // Build children first if present
        const topic_level = hasChildren
            ? (() => {
                const mapped = node.children.map(c => this.topicNodeToJson(c, strict as any));
                return (mapped.length === 1 ? mapped[0] : mapped) as JsonTopicLevelUnion;
            })()
            : undefined;

        const subscription = hasSub ? this.subscriptionToJson(node.subscription!) : undefined;

        if (strict) {
            if (!topic_level && !subscription) {
                throw new Error(`Invalid topic node "${name}": must have children or subscription.`);
            }
            // return the strict union members
            if (topic_level && subscription) return { name, topic_level, subscription };
            if (topic_level) return { name, topic_level };
            return { name, subscription: subscription! };
        }

        // non-strict: allow empty node
        const out: JsonTopicNodeLoose = { name };
        if (topic_level) out.topic_level = topic_level;
        if (subscription) out.subscription = subscription;
        return out;
    }


    private static topicUnionToArray(union?: JsonTopicLevelUnion): JsonTopicNode[] {
        if (!union) return [];
        return Array.isArray(union) ? union : [union];
    }

    /* ============================================================
       SUBSCRIPTIONS
       ============================================================ */

    private static subscriptionFromJson(json: JsonSubscription): SubscriptionUI {
        const {qos = 0, type = '', ...otherRules} = json;
        const shared = {qos: qos as QoS, type, otherRules};
        let result: SubscriptionUI;
        if (json.static) {
            delete otherRules.static;
            const mappings = this.normalizeArray(json.static).map(rule => this.staticMappingFromJson(rule));
            result = {...shared, kind: 'static', mappings};
        } else if (json.value || json.json) {
            const kind = json.value ? 'value' : 'json';
            delete otherRules[kind];
            const mappings = this.normalizeArray(json[kind]!).map(rule => this.templateMappingFromJson(rule));
            result = {...shared, kind, mappings};
        } else {
            throw new Error('Invalid subscription. Select a mapping kind.');
        }

        return result;
    }

    private static subscriptionToJson(sub: SubscriptionUI): JsonSubscription {
        const out: JsonSubscription = {...sub.otherRules, qos: sub.qos, type: sub.type};

        if (sub.kind === 'static') {
            out.static = sub.mappings.map(m => this.staticMappingToJson(m));
        } else {
            out[sub.kind] = this.mappingEntriesToUnion(sub.mappings.map(m => this.templateMappingToJson(m)));
        }

        return out;
    }

    /* ============================================================
       MAPPINGS
       ============================================================ */

    private static staticMappingFromJson(json: JsonStaticMapping): StaticMappingUI {
        return {
            mappedTopic: json.mapped_topic,
            retain: json.retain ?? false,
            qos: (json.qos ?? 0) as QoS,
            delay: json.delay === -1 ? null : json.delay ?? null,
            messageMappings: this.messageMappingUnionToArray(json.message_mapping)
                .map(m => this.messageMappingFromJson(m)),
        };
    }

    private static templateMappingFromJson(json: any): ValueTemplateMappingUI {
        return {
            mappedTopic: json.mapped_topic,
            mappingTemplate: json.mapping_template ?? '',
            retain: json.retain ?? false,
            qos: (json.qos ?? 0) as QoS,
            suppressions: json.suppressions ?? [],
            delay: json.delay === -1 ? null : json.delay ?? null,
        };
    }

    private static messageMappingFromJson(json: any): MessageMappingUI {
        return {
            message: json.message,
            mappedMessage: json.mapped_message,
        };
    }

    private static staticMappingToJson(m: StaticMappingUI): JsonStaticMapping {
        const msgs = (m.messageMappings ?? []).map(mm => this.messageMappingToJson(mm));

        if (msgs.length === 0) {
            throw new Error(`Invalid static mapping for "${m.mappedTopic ?? ''}": messageMappings must not be empty.`);
        }

        const out: JsonStaticMapping = {
            mapped_topic: m.mappedTopic ?? "",
            message_mapping: (msgs.length === 1 ? msgs[0] : msgs) as any,
        };

        out.retain = m.retain ?? false;
        out.qos = m.qos ?? 0;
        out.delay = m.delay ?? -1;

        return out;
    }

    private static messageMappingToJson(m: MessageMappingUI): JsonMessageMapping {
        return {
            message: m.message ?? "",
            mapped_message: m.mappedMessage ?? "",
        };
    }

    private static templateMappingToJson(m: ValueTemplateMappingUI): JsonMappingEntry {
        return {
            mapped_topic: m.mappedTopic ?? "",
            mapping_template: m.mappingTemplate,
            retain: m.retain ?? false,
            qos: m.qos ?? 0,
            suppressions: m.suppressions ?? [],
            delay: m.delay ?? -1,
        };
    }

    /* ============================================================
       HELPERS
       ============================================================ */

    private static normalizeArray<T>(value: T | T[]): T[] {
        return Array.isArray(value) ? value : [value];
    }

    private static messageMappingUnionToArray(union?: JsonMessageMappingUnion): any[] {
        if (!union) return [];
        return Array.isArray(union) ? union : [union];
    }

    private static mappingEntriesToUnion(entries: JsonMappingEntry[]): JsonMappingUnion {
        // union: single object if length === 1, else array
        if (entries.length === 1) return entries[0];
        return entries;
    }
}
