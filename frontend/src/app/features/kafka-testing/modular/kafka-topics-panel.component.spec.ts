import { TestBed } from '@angular/core/testing';
import { provideZonelessChangeDetection } from '@angular/core';
import { KafkaTopicsPanelComponent } from './kafka-topics-panel.component';
import { By } from '@angular/platform-browser';

describe('KafkaTopicsPanelComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [KafkaTopicsPanelComponent],
      providers: [provideZonelessChangeDetection()]
    }).compileComponents();
  });

  it('creates', () => {
    const fixture = TestBed.createComponent(KafkaTopicsPanelComponent);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('emits createTopic on valid submit', () => {
    const fixture = TestBed.createComponent(KafkaTopicsPanelComponent);
    const comp = fixture.componentInstance;
    spyOn(comp.createTopic, 'emit');
    comp.form.patchValue({ name: 'test-topic', partitions: 1, replication_factor: 1 });
    fixture.detectChanges();
  const createBtn = fixture.debugElement.query(By.css('.create-form button[mat-raised-button]'))?.nativeElement as HTMLButtonElement;
    createBtn.click();
    expect(comp.createTopic.emit).toHaveBeenCalled();
  });
});
