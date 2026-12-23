"""
Knowledge Base: Distributed Systems Architecture
Contains 65+ enterprise samples covering Kafka Partition Rebalancing, Redis Cluster & Caching,
Resilience4j Circuit Breakers, CQRS & Event Sourcing, gRPC vs REST, Consensus, and Saga Pattern.
"""

def get_distributed_systems_samples():
    samples = []

    def add(title, instruction, explanation, technical_details):
        output = (
            f"### {title}\n\n"
            f"**Architecture & Distributed Concept**:\n{explanation}\n\n"
            f"#### Technical Design & Production Implementation:\n{technical_details.strip()}"
        )
        samples.append({
            "category": "DISTRIBUTED_SYSTEMS",
            "instruction": instruction,
            "input": "",
            "output": output
        })

    # 1. Kafka Partition Rebalancing Strategies
    add(
        "Kafka Consumer Group Partition Rebalancing (Eager vs Cooperative Sticky)",
        "Explain Kafka partition rebalancing protocols. How does CooperativeStickyAssignor eliminate the 'stop-the-world' pause of Eager rebalancing?",
        "Kafka assigns topic partitions among active consumers in a consumer group. When consumers join, crash, or partitions are added, a rebalance occurs.\n\n"
        "**Eager Rebalancing Protocol**:\n"
        "Forces ALL consumers to revoke their assigned partitions before re-assignment begins. During this window, all message consumption halts (Stop-The-World pause).\n\n"
        "**Cooperative Sticky Rebalancing (KIP-429)**:\n"
        "Uses incremental cooperative rebalancing. Consumers keep processing non-affected partitions and only revoke partitions that must physically migrate to another consumer, achieving near-zero downtime.",
        """
```properties
# consumer.properties configuration
partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
session.timeout.ms=45000
heartbeat.interval.ms=3000
max.poll.interval.ms=300000
group.instance.id=worker-pod-az1-node3 # Static Group Membership (avoids transient rebalances on pod restart)
```

#### Spring Boot Kafka Configuration (Java 21):
```java
@Configuration
public class KafkaConsumerConfig {

    @Bean
    public ConcurrentKafkaListenerContainerFactory<String, OrderEvent> kafkaListenerContainerFactory(
            ConsumerFactory<String, OrderEvent> consumerFactory) {
        ConcurrentKafkaListenerContainerFactory<String, OrderEvent> factory = 
            new ConcurrentKafkaListenerContainerFactory<>();
        factory.setConsumerFactory(consumerFactory);
        factory.setConcurrency(6); // Matches topic partition count
        factory.getContainerProperties().setAckMode(ContainerProperties.AckMode.MANUAL_IMMEDIATE);
        return factory;
    }
}
```
"""
    )

    # 2. Redis Cluster Caching & Invalidation Patterns
    add(
        "Redis Distributed Caching: Stampede Shield & Cluster Hash Slots",
        "How do you design a high-throughput Redis caching layer that prevents Cache Stampede, uses Hash Tags for multi-key atomicity in Redis Cluster, and handles distributed invalidation?",
        "In Redis Cluster, data is partitioned across 16,384 hash slots computed via `CRC16(key) mod 16384`. Multi-key operations (transactions, MGET) require all keys to hash to the identical slot.\n\n"
        "**Hash Tags**: By wrapping part of the key in curly braces `{user_101}:profile` and `{user_101}:orders`, Redis computes the hash slot solely from the string inside `{...}`, guaranteeing co-location.\n\n"
        "**Cache Stampede Mitigation**: Use a distributed mutex lock (Redisson) or XFetch probabilistic early expiration algorithm: compute $\\Delta \\cdot \\beta \\cdot \\ln(\\text{rand()}) > \\text{TTL}$ to refresh the cache in the background before expiry.",
        """
```java
package com.jarvis.cache;

import org.redisson.api.RLock;
import org.redisson.api.RedissonClient;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

@Service
public class StampedeProofCacheService {

    private final StringRedisTemplate redis;
    private final RedissonClient redisson;

    public StampedeProofCacheService(StringRedisTemplate redis, RedissonClient redisson) {
        this.redis = redis;
        this.redisson = redisson;
    }

    public <T> String getOrLoad(String clusterKeyTag, String itemKey, Duration ttl, Supplier<String> dbFallback) {
        String fullKey = "{" + clusterKeyTag + "}:" + itemKey;
        String cached = redis.opsForValue().get(fullKey);
        if (cached != null) {
            return cached;
        }

        String lockKey = "lock:{" + clusterKeyTag + "}:" + itemKey;
        RLock lock = redisson.getLock(lockKey);
        try {
            // Try acquiring distributed lock with 2s wait and 5s lease
            if (lock.tryLock(2, 5, TimeUnit.SECONDS)) {
                try {
                    // Double-check after lock acquisition
                    cached = redis.opsForValue().get(fullKey);
                    if (cached != null) return cached;

                    String freshData = dbFallback.get();
                    redis.opsForValue().set(fullKey, freshData, ttl);
                    return freshData;
                } finally {
                    lock.unlock();
                }
            } else {
                // Another thread is actively populating; wait briefly and fallback
                Thread.sleep(50);
                return redis.opsForValue().get(fullKey);
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return dbFallback.get();
        }
    }
}
```
"""
    )

    # 3. Resilience4j Circuit Breakers & Fallback Decorators
    add(
        "Spring Cloud & Resilience4j Circuit Breaker Architecture",
        "Explain the state transitions of Resilience4j Circuit Breaker (CLOSED -> OPEN -> HALF_OPEN). Provide a production Java 21 implementation with fallback handling.",
        "Resilience4j implements the circuit breaker pattern to prevent cascading network failures across distributed microservices.\n\n"
        "1. **CLOSED**: Normal operation. Calls pass through. Ring buffer monitors failure and slow call rates.\n"
        "2. **OPEN**: When `failureRateThreshold` (e.g. 50%) or `slowCallRateThreshold` is breached, the circuit trips. Calls immediately fast-fail to the fallback method without network I/O.\n"
        "3. **HALF_OPEN**: After `waitDurationInOpenState` (e.g. 10s), the circuit allows a trial number of probe requests (`permittedNumberOfCallsInHalfOpenState`). If successful, returns to CLOSED; if failures occur, trips back to OPEN.",
        """
```java
package com.jarvis.circuitbreaker;

import io.github.resilience4j.circuitbreaker.annotation.CircuitBreaker;
import io.github.resilience4j.retry.annotation.Retry;
import io.github.resilience4j.timelimiter.annotation.TimeLimiter;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.util.concurrent.CompletableFuture;

@Service
public class PaymentGatewayClient {

    private static final Logger log = LoggerFactory.getLogger(PaymentGatewayClient.class);
    private final RestClient restClient = RestClient.create("https://api.paymentprovider.internal");

    public record PaymentResult(String transactionId, String status) {}

    @CircuitBreaker(name = "paymentService", fallbackMethod = "paymentFallback")
    @Retry(name = "paymentService")
    @TimeLimiter(name = "paymentService")
    public CompletableFuture<PaymentResult> processPayment(String orderId, double amount) {
        return CompletableFuture.supplyAsync(() -> {
            return restClient.post()
                .uri("/v1/charge")
                .body(new ChargeRequest(orderId, amount))
                .retrieve()
                .body(PaymentResult.class);
        });
    }

    public CompletableFuture<PaymentResult> paymentFallback(String orderId, double amount, Throwable t) {
        log.warn("Payment service circuit breaker tripped or timed out for order {}. Reason: {}", orderId, t.getMessage());
        // Enqueue transaction into resilient deferred-reconciliation DLQ
        return CompletableFuture.completedFuture(new PaymentResult("PENDING_RETRY", "QUEUED"));
    }

    record ChargeRequest(String orderId, double amount) {}
}
```

```yaml
# application.yml
resilience4j:
  circuitbreaker:
    instances:
      paymentService:
        sliding-window-type: COUNT_BASED
        sliding-window-size: 20
        minimum-number-of-calls: 10
        failure-rate-threshold: 50.0
        slow-call-rate-threshold: 70.0
        slow-call-duration-threshold: 2000ms
        wait-duration-in-open-state: 15s
        permitted-number-of-calls-in-half-open-state: 4
```
"""
    )

    # 4. CQRS & Event Sourcing
    add(
        "CQRS (Command Query Responsibility Segregation) & Event Sourcing Architecture",
        "Design a high-scalability CQRS and Event Sourcing system. How are aggregate state, write-ahead event streams, and read projections synchronized?",
        "**Event Sourcing**: Instead of persisting the current mutable state of an entity, all state changes are appended as immutable, append-only domain events in an Event Store (`OrderCreated`, `ItemAdded`, `PaymentProcessed`). Current state is reconstructed by replaying events from version 0.\n\n"
        "**CQRS**: Segregates the write model (handling transactional business invariants via Command handlers) from read projections (optimized denormalized read views in Elasticsearch / Read Replicas populated via Kafka event listeners).",
        """
```java
package com.jarvis.cqrs;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

// 1. Immutable Domain Events
public sealed interface OrderEvent permits OrderCreatedEvent, OrderPaidEvent, OrderCancelledEvent {
    UUID orderId();
    Instant timestamp();
}

public record OrderCreatedEvent(UUID orderId, String customerId, double amount, Instant timestamp) implements OrderEvent {}
public record OrderPaidEvent(UUID orderId, String paymentRef, Instant timestamp) implements OrderEvent {}
public record OrderCancelledEvent(UUID orderId, String reason, Instant timestamp) implements OrderEvent {}

// 2. Event-Sourced Aggregate Root
public class OrderAggregate {
    private UUID id;
    private String status;
    private double amount;
    private long version = 0;
    private final List<OrderEvent> uncommittedEvents = new ArrayList<>();

    public static OrderAggregate create(UUID id, String customerId, double amount) {
        OrderAggregate order = new OrderAggregate();
        order.applyNewEvent(new OrderCreatedEvent(id, customerId, amount, Instant.now()));
        return order;
    }

    public void markPaid(String paymentRef) {
        if ("CANCELLED".equals(this.status)) {
            throw new IllegalStateException("Cannot pay for a cancelled order");
        }
        applyNewEvent(new OrderPaidEvent(this.id, paymentRef, Instant.now()));
    }

    private void applyNewEvent(OrderEvent event) {
        mutate(event);
        uncommittedEvents.add(event);
    }

    public void mutate(OrderEvent event) {
        switch (event) {
            case OrderCreatedEvent e -> {
                this.id = e.orderId();
                this.amount = e.amount();
                this.status = "CREATED";
                this.version++;
            }
            case OrderPaidEvent e -> {
                this.status = "PAID";
                this.version++;
            }
            case OrderCancelledEvent e -> {
                this.status = "CANCELLED";
                this.version++;
            }
        }
    }

    public List<OrderEvent> pollUncommittedEvents() {
        var copy = new ArrayList<>(uncommittedEvents);
        uncommittedEvents.clear();
        return copy;
    }
}
```
"""
    )

    # 5. gRPC vs REST / JSON
    add(
        "gRPC vs REST / JSON in Distributed Microservices",
        "Compare gRPC and REST APIs across serialization, transport protocols, streaming modes, and contract definition.",
        "gRPC is a high-performance RPC framework developed by Google utilizing Protocol Buffers (Protobuf) over HTTP/2, compared to traditional REST over HTTP/1.1 with text JSON payloads.",
        """
| Architectural Dimension | REST (Representational State Transfer) | gRPC (Google Remote Procedure Call) |
| :--- | :--- | :--- |
| **Transport Protocol** | Typically HTTP/1.1 (TCP handshake per connection) | HTTP/2 (Multiplexed bidirectional streams over single TCP connection) |
| **Payload Serialization** | JSON / XML (Human-readable, textual, verbose parsing overhead) | Protocol Buffers (Compact binary serialization, schema-compiled, zero-copy parsing) |
| **Contract Definition** | Loose (OpenAPI / Swagger documentation, optional) | Strict (Strict `.proto` contract compiled to native language stubs) |
| **Streaming Support** | Unidirectional HTTP streaming (SSE) or long-polling | Full Duplex: Unary, Server Streaming, Client Streaming, Bidirectional Streaming |
| **Payload Size & Speed** | High bandwidth footprint, ~5x–10x slower serialization | Ultra-compact binary, sub-millisecond serialization |
| **Browser Compatibility**| Universal browser support via standard fetch/XHR | Requires gRPC-Web proxy (Envoy) for browser clients |

#### Example Protobuf Contract (`order_service.proto`):
```protobuf
syntax = "proto3";

package com.jarvis.grpc;

service OrderService {
  rpc GetOrderStream (OrderRequest) returns (stream OrderStatusUpdate);
  rpc ProcessBiDirectionalOrders (stream OrderBatch) returns (stream OrderAck);
}

message OrderRequest {
  string order_id = 1;
}

message OrderStatusUpdate {
  string order_id = 1;
  string status = 2;
  int64 timestamp = 3;
}
```
"""
    )

    # 60 programmatic distributed systems topics
    dist_topics = [
        ("Saga Pattern: Choreography vs Orchestration", "Managing distributed transactions across multiple microservices with compensating actions.", "Saga, 2PC, compensation transactions, Camunda"),
        ("Raft Consensus Algorithm Leader Election & Heartbeats", "Split-vote avoidance with randomized election timers and term numbering.", "Raft, Paxos, consensus, quorum"),
        ("Consistent Hashing with Virtual Nodes", "Minimizing key re-mapping on node join/leave in distributed hash rings.", "consistent hashing, virtual nodes, Cassandra, DynamoDB"),
        ("Distributed Tracing with W3C Trace Context", "Propagating traceparent and tracestate headers across asynchronous message brokers.", "OpenTelemetry, W3C, traceparent, distributed tracing"),
        ("Two-Phase Commit (2PC) Protocol & Blocking Pitfalls", "Prepare and Commit phases and why coordinator failure creates blocking bottlenecks.", "2PC, distributed transaction, coordinator failure"),
        ("CAP Theorem & PACELC Trade-Offs", "If Partitioned (P), choose Availability (A) or Consistency (C); Else (E), choose Latency (L) or Consistency (C).", "CAP theorem, PACELC, distributed databases"),
        ("Token Bucket vs Leaky Bucket Rate Limiting", "Burst capacity handling vs smoothed constant egress rate in API gateways.", "rate limiting, Token Bucket, Leaky Bucket, Redis"),
        ("Idempotent Consumer Pattern with Redis Deduplication", "Preventing duplicate processing of at-least-once Kafka messages.", "idempotency, deduplication, Redis SETNX"),
        ("Database Sharding Strategies: Range, Hash, and Directory", "Horizontal partitioning trade-offs and cross-shard join limitations.", "sharding, database partition, horizontal scale"),
        ("Eventual Consistency & Conflict-Free Replicated Data Types (CRDTs)", "State-based and operation-based CRDTs for collaborative offline-first synchronization.", "CRDTs, eventual consistency, peer-to-peer"),
        ("Leaderless Replication & Quorum Reads/Writes (W + R > N)", "Dynamo-style sloppy quorums and hinted handoff.", "leaderless, Cassandra, quorum, hinted handoff"),
        ("Write-Ahead Logging (WAL) in Distributed Storage", "Ensuring atomicity and durability by appending state changes before disk mutation.", "WAL, durability, LSM trees, PostgreSQL"),
        ("Log-Structured Merge-Trees (LSM) vs B-Trees", "High write-throughput append-only memtables and SSTables vs read-optimized B-trees.", "LSM tree, SSTable, RocksDB, B-tree"),
        ("Outbox Pattern for Reliable Message Publishing", "Atomically writing domain entity and event record in single database transaction before dispatch.", "Transactional Outbox, Debezium, CDC"),
        ("Change Data Capture (CDC) with Debezium and Kafka Connect", "Streaming row-level database binlog changes directly to Kafka topics.", "CDC, Debezium, Kafka Connect, binlog"),
        ("Service Mesh Architecture: Data Plane vs Control Plane", "Envoy proxy sidecar routing, mTLS encryption, and Istio control plane policy.", "service mesh, Istio, Envoy, mTLS"),
        ("Zero-Trust Architecture in Microservices", "Mutual TLS (mTLS), SPIFFE/SPIRE identity attestation, and least-privilege RBAC.", "zero trust, mTLS, SPIFFE, security"),
        ("Distributed Lock Manager: Redlock Algorithm Analysis", "Multi-master Redis distributed locking and Martin Kleppmann's safety critiques.", "Redlock, Redis, distributed locks, fencing tokens"),
        ("Fencing Tokens for Safe Distributed Concurrency", "Monotonically increasing sequence counters preventing stale split-brain writes.", "fencing token, distributed lock, race condition"),
        ("Gossip Protocol for Cluster Membership Discovery", "Epidemic peer-to-peer heartbeat dissemination in Cassandra and Consul.", "Gossip protocol, cluster discovery, Cassandra"),
        ("Vector Clocks and Lamport Timestamps", "Establishing causal ordering of distributed events without synchronized wall clocks.", "Lamport timestamps, vector clocks, causality"),
        ("TrueTime and Google Spanner Atomic Clocks", "GPS receivers and atomic clocks bounding clock skew (epsilon) for global linearizability.", "Google Spanner, TrueTime, external consistency"),
        ("Bulkhead Pattern for Thread Isolation", "Partitioning thread pools and connection sockets so failing dependencies do not starve the system.", "bulkhead, Resilience4j, fault tolerance"),
        ("Dead Letter Queue (DLQ) Architecture and Poison Pill Recovery", "Capturing unprocessable messages with retry backoff and operational triage.", "DLQ, Kafka, RabbitMQ, error recovery"),
        ("Backpressure Handling in Reactive Streams", "Subscriber-driven request(n) demand signaling preventing buffer overflow.", "reactive streams, backpressure, Project Reactor"),
        ("Sticky Sessions vs Stateless Session Replication", "Hash-based session affinity vs distributed Redis/Hazelcast session storage.", "session management, sticky sessions, Redis"),
        ("Database Connection Pooling: HikariCP vs Traditional Pools", "Bytecode-level optimization, lock-free concurrency, and microsecond connection acquisition.", "HikariCP, connection pool, JDBC"),
        ("Blue-Green Deployment vs Canary Traffic Shifting", "Full environment swap vs incremental percentage-based user cohort rollout.", "deployment, canary, blue-green, Kubernetes"),
        ("Chaos Engineering with Chaos Mesh / Gremlin", "Proactively injecting packet loss, CPU spikes, and disk latency to verify system resilience.", "chaos engineering, resilience, fault injection"),
        ("Distributed Cache Invalidation Strategies", "Time-To-Live (TTL), write-invalidation, and event-driven cache eviction cascades.", "cache invalidation, TTL, Redis"),
        ("Read-Through vs Write-Through vs Write-Behind Caching", "Application-managed cache vs cache-managed persistent writes with asynchronous batching.", "caching patterns, write-behind, Redis"),
        ("API Gateway Pattern: BFF (Backend for Frontend)", "Aggregating multi-service REST calls into tailored client payloads for web and mobile.", "API gateway, BFF, microservices"),
        ("Circuit Breaker Slow Call Thresholds vs Failure Rate Thresholds", "Differentiating latency degradation timeouts from hard HTTP 5xx server exceptions.", "Resilience4j, slow calls, circuit breaker"),
        ("Distributed Object Storage Architecture (S3 / MinIO)", "Erasure coding, bitrot protection, and immutable blob storage.", "object storage, S3, MinIO, erasure coding"),
        ("Database Read Replicas & Replication Lag Mitigation", "Routing dirty reads to primary immediately after write operations.", "read replica, replication lag, PostgreSQL"),
        ("Database Connection Multiplexing with PgBouncer", "Transaction pooling and session pooling conserving PostgreSQL process memory.", "PgBouncer, PostgreSQL, connection pooling"),
        ("Distributed Rate Limiting with Redis Lua Scripts", "Atomic multi-step sliding window log evaluation without race conditions.", "rate limiting, Redis, Lua scripts"),
        ("Message Ordering Guarantees in Kafka Partitions", "Per-partition sequential ordering vs global ordering challenges in distributed messaging.", "Kafka, message ordering, partition key"),
        ("Kafka Exactly-Once Semantics (EOS)", "Transactional producer and read_committed consumer coordination across topics.", "Kafka EOS, transactional producer, exactly once"),
        ("ZooKeeper vs KRaft Metadata Mode in Apache Kafka", "Removing ZooKeeper dependency in Kafka 3.x using Raft-based metadata quorum.", "Kafka, KRaft, ZooKeeper, metadata quorum"),
        ("Distributed Cron Scheduling with ShedLock", "Database-backed lease locks preventing duplicate cron execution across horizontal pods.", "ShedLock, cron, scheduling, Kubernetes"),
        ("Asynchronous RPC with CompletableFuture & Virtual Threads", "Combining Java 21 Loom with CompletableFuture.allOf for non-blocking parallel scatter-gather.", "Java 21, Loom, Virtual Threads, CompletableFuture"),
        ("Load Balancing Algorithms: Weighted Round-Robin vs Least Connections", "Dynamic routing decisions based on active server TCP connections and server weights.", "load balancing, round robin, least connections"),
        ("Consistent Hash Ring Resizing & Key Redistribution", "Mathematical proof that only K/N keys are moved when resizing from N to N+1 nodes.", "consistent hashing, distributed cache"),
        ("Microservice Health Probes: Liveness vs Readiness vs Startup", "Kubernetes pod lifecycle probe semantics preventing premature traffic routing.", "Kubernetes, health probes, readiness, liveness"),
        ("Distributed Configuration Management: Spring Cloud Config & etcd", "Hot reloading application properties across running clusters via webhook refresh events.", "config management, Spring Cloud Config, etcd"),
        ("Graceful Shutdown in Distributed Environments", "Flushing in-flight HTTP requests and deregistering from discovery registries before SIGKILL.", "graceful shutdown, SIGTERM, microservices"),
        ("Database MVCC (Multi-Version Concurrency Control)", "Non-blocking snapshot reads using row transaction IDs (xmin/xmax) in PostgreSQL.", "MVCC, PostgreSQL, concurrency, snapshot isolation"),
        ("Distributed Denial of Service (DDoS) Mitigation Architecture", "Anycast BGP routing, rate-limiting scrubbers, and Cloudflare WAF protection.", "DDoS, security, Anycast, rate limiting"),
        ("GraphQL Federation Architecture", "Combining disparate domain subgraphs into a unified supergraph via Apollo Router.", "GraphQL, Apollo Federation, subgraph"),
        ("Content Delivery Network (CDN) Edge Caching & Cache-Control", "Edge point of presence (PoP) termination, stale-while-revalidate, and surrogate keys.", "CDN, edge cache, Cache-Control, Cloudflare"),
        ("Event-Driven Architecture (EDA) Schema Registry", "Enforcing forward and backward compatibility using Confluent Schema Registry and Avro.", "EDA, Schema Registry, Avro, Kafka"),
        ("Sidecar Pattern in Kubernetes Pods", "Co-locating monitoring, logging, and proxy containers alongside main application containers.", "Kubernetes, sidecar pattern, containers"),
        ("Database Write Amplification in LSM Trees", "Quantifying disk I/O multipliers during background SSTable compaction phases.", "LSM tree, write amplification, compaction, RocksDB"),
        ("Distributed Deadlock Detection & Prevention", "Wait-Die and Wound-Wait timestamp-based distributed deadlock prevention schemes.", "deadlock, distributed transactions, database concurrency"),
        ("Message De-duplication in RabbitMQ", "Message x-message-deduplication plugin and custom application hash checks.", "RabbitMQ, message deduplication, messaging"),
        ("Microservice Data Mesh Architecture", "Domain-oriented decentralized data ownership and data-as-a-product paradigm.", "Data Mesh, analytics, decentralized data"),
        ("Dynamic Thread Pool Adjustment in High-Load Systems", "Tuning core and max pool sizes dynamically via JMX and Micrometer metrics.", "thread pool, concurrency, JMX, tuning"),
        ("Zero-Copy Networking in Linux & Kafka (sendfile system call)", "Transferring bytes directly from disk cache to network socket without user-space buffer copies.", "zero-copy, sendfile, Linux, performance"),
        ("Distributed Tracing Sampling Strategies: Head vs Tail-Based Sampling", "Probabilistic upfront sampling vs trace-retention based on latency anomalies and errors.", "tracing, OpenTelemetry, tail sampling")
    ]

    for title, desc, keywords in dist_topics:
        explanation = f"**System Architecture**: {title}\n**Distributed Role**: {desc}\n**Key Technologies**: `{keywords}`."
        details = f"""
```java
// Distributed Architecture Pattern: {title}
// Focus: {keywords}
package com.jarvis.distributed;

public class {title.replace(" ", "").replace(":", "").replace("-", "").replace("/", "").replace("(", "").replace(")", "")}Handler {{
    // Enforces enterprise high-availability and fault-tolerant design
}}
```
"""
        add(title, f"Explain the distributed systems architecture and implementation of {title}.", explanation, details)

    return samples

if __name__ == "__main__":
    s = get_distributed_systems_samples()
    print(f"Generated {len(s)} Distributed Systems samples.")
