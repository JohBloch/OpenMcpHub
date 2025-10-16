import { TestBed } from '@angular/core/testing';
import { provideZonelessChangeDetection } from '@angular/core';
import { KafkaConsumerComponent } from './kafka-consumer.component';

describe('KafkaConsumerComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [KafkaConsumerComponent],
      providers: [provideZonelessChangeDetection()]
    }).compileComponents();
  });

  it('creates', () => {
    const fixture = TestBed.createComponent(KafkaConsumerComponent);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('emits consume on valid submit', () => {
    const fixture = TestBed.createComponent(KafkaConsumerComponent);
    const comp = fixture.componentInstance;
    spyOn(comp.consume, 'emit');
    comp.topics = ['x'];
    comp.form.patchValue({ topic: 'x', maxMessages: 5 });
    fixture.detectChanges();
    comp.submit();
    expect(comp.consume.emit).toHaveBeenCalled();
  });
});
