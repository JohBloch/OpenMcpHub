import { TestBed } from '@angular/core/testing';
import { provideZonelessChangeDetection } from '@angular/core';
import { KafkaProducerComponent } from './kafka-producer.component';
import { By } from '@angular/platform-browser';

describe('KafkaProducerComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [KafkaProducerComponent],
      providers: [provideZonelessChangeDetection()]
    }).compileComponents();
  });

  it('creates', () => {
    const fixture = TestBed.createComponent(KafkaProducerComponent);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('emits sendMessage when form valid and clicked', () => {
    const fixture = TestBed.createComponent(KafkaProducerComponent);
    const comp = fixture.componentInstance;
    comp.topics = ['a'];
    spyOn(comp.sendMessage, 'emit');
    comp.form.patchValue({ topic: 'a', value: 'hello' });
    fixture.detectChanges();
    const btn = fixture.debugElement.query(By.css('button.mat-raised-button'))?.nativeElement as HTMLButtonElement;
    btn.click();
    expect(comp.sendMessage.emit).toHaveBeenCalled();
  });
});
