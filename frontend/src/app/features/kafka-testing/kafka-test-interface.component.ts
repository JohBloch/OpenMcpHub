// Modular parent component for Kafka testing interface.
import { Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatTabsModule } from '@angular/material/tabs';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { MatDividerModule } from '@angular/material/divider';
import { McpServerService } from '../../core/services/mcp-server.service';
import { KafkaConfig, KafkaTopicConfig } from '../../core/models/mcp-server.types';
import { KafkaConnectionFormComponent } from './modular/kafka-connection-form.component';
import { KafkaTopicsPanelComponent } from './modular/kafka-topics-panel.component';
import { KafkaProducerComponent } from './modular/kafka-producer.component';
import { KafkaConsumerComponent } from './modular/kafka-consumer.component';

@Component({
  selector: 'app-kafka-test-interface',
  standalone: true,
  imports: [
    CommonModule,
    MatTabsModule,
    MatSnackBarModule,
    MatIconModule,
    MatCardModule,
    MatDividerModule,
    KafkaConnectionFormComponent,
    KafkaTopicsPanelComponent,
    KafkaProducerComponent,
    KafkaConsumerComponent
  ],
  template: `
  <div class="kafka-test-interface">
    <div class="page-header">
      <h1><mat-icon>stream</mat-icon> Kafka KRaft Testing Interface</h1>
      <p>Test your Kafka cluster connectivity & basic operations (no Zookeeper).</p>
    </div>

    <app-kafka-connection-form
      (connect)="onConnect($event)"
      (health)="onHealth()"
      [testing]="testing"
      [connectionTested]="connectionTested"
    ></app-kafka-connection-form>

    <ng-container *ngIf="connectionTested">
      <mat-tab-group>
        <mat-tab label="Topics">
          <app-kafka-topics-panel
            [topics]="topics"
            (refresh)="refreshTopics()"
            (createTopic)="createTopic($event)"
            (deleteTopic)="deleteTopic($event)"
          ></app-kafka-topics-panel>
        </mat-tab>
        <mat-tab label="Producer">
          <app-kafka-producer
            [topics]="topics"
            (sendMessage)="sendMessage($event)"
          ></app-kafka-producer>
        </mat-tab>
        <mat-tab label="Consumer">
          <app-kafka-consumer
            [topics]="topics"
            [messages]="consumedMessages"
            (consume)="consumeMessages($event)"
          ></app-kafka-consumer>
        </mat-tab>
      </mat-tab-group>
    </ng-container>
  </div>
  `,
  styles: [`
    .kafka-test-interface { padding:24px; max-width:1200px; margin:0 auto; }
    .page-header { text-align:center; margin-bottom:24px; }
    .page-header h1 { display:flex; justify-content:center; align-items:center; gap:8px; margin:0 0 8px; color:#1976d2; }
  `]
})
export class KafkaTestInterfaceComponent {
  private svc = inject(McpServerService);
  private snack = inject(MatSnackBar);

  testing = false;
  connectionTested = false;
  currentConfig: KafkaConfig | null = null;
  topics: string[] = [];
  consumedMessages: any[] = [];

  onConnect(cfg: KafkaConfig) {
    this.testing = true;
    this.svc.testKafkaConnection(cfg).subscribe({
      next: res => {
        this.testing = false;
        if (res.success) {
          this.currentConfig = cfg;
          this.connectionTested = true;
          this.snack.open('Kafka connection successful', 'Close', { duration: 2500 });
          this.refreshTopics();
        } else {
          this.snack.open(`Connection failed: ${res.message}`, 'Close', { duration: 4500 });
        }
      },
      error: err => { this.testing = false; this.snack.open(`Connection error: ${err.message}`, 'Close', { duration: 4500 }); }
    });
  }

  onHealth() {
    if (!this.currentConfig) return;
    this.svc.getKafkaClusterHealth(this.currentConfig).subscribe({
      next: _ => this.snack.open('Cluster health OK', 'Close', { duration: 2500 }),
      error: e => this.snack.open(`Health check failed: ${e.message}`, 'Close', { duration: 4500 })
    });
  }

  refreshTopics() {
    if (!this.currentConfig) return;
    this.svc.getKafkaTopics(this.currentConfig).subscribe({
      next: t => { this.topics = t; this.snack.open(`Loaded ${t.length} topics`, 'Close', { duration: 2000 }); },
      error: e => this.snack.open(`Load topics failed: ${e.message}`, 'Close', { duration: 4500 })
    });
  }

  createTopic(payload: { name: string; partitions: number; replication_factor: number; config?: Record<string,string> }) {
    if (!this.currentConfig) return;
    const topicCfg: KafkaTopicConfig = {
      name: payload.name,
      partitions: payload.partitions,
      replication_factor: payload.replication_factor,
      config: payload.config || { 'cleanup.policy': 'delete', 'retention.ms': '86400000' }
    } as KafkaTopicConfig;
    this.svc.createKafkaTopic(this.currentConfig, topicCfg).subscribe({
      next: r => {
        if (r.success) { this.snack.open('Topic created', 'Close', { duration: 2500 }); this.refreshTopics(); }
        else this.snack.open(`Create failed: ${r.message}`, 'Close', { duration: 4500 });
      },
      error: e => this.snack.open(`Create topic error: ${e.message}`, 'Close', { duration: 4500 })
    });
  }

  deleteTopic(name: string) {
    if (!this.currentConfig) return;
    this.svc.deleteKafkaTopic(this.currentConfig, name).subscribe({
      next: r => {
        if (r.success) { this.snack.open('Topic deleted', 'Close', { duration: 2500 }); this.refreshTopics(); }
        else this.snack.open(`Delete failed: ${r.message}`, 'Close', { duration: 4500 });
      },
      error: e => this.snack.open(`Delete topic error: ${e.message}`, 'Close', { duration: 4500 })
    });
  }

  sendMessage(payload: { topic: string; key?: string; value: string }) {
    if (!this.currentConfig) return;
    this.svc.sendKafkaMessage(this.currentConfig, payload.topic, { key: payload.key || null, value: payload.value }).subscribe({
      next: r => {
        if (r.success) this.snack.open('Message sent', 'Close', { duration: 2500 });
        else this.snack.open(`Send failed: ${r.message}`, 'Close', { duration: 4500 });
      },
      error: e => this.snack.open(`Send error: ${e.message}`, 'Close', { duration: 4500 })
    });
  }

  consumeMessages(payload: { topic: string; maxMessages: number }) {
    if (!this.currentConfig) return;
    this.svc.consumeKafkaMessages(this.currentConfig, payload.topic, payload.maxMessages).subscribe({
      next: msgs => { this.consumedMessages = msgs; this.snack.open(`Consumed ${msgs.length} messages`, 'Close', { duration: 2500 }); },
      error: e => this.snack.open(`Consume error: ${e.message}`, 'Close', { duration: 4500 })
    });
  }
}