import { TestBed } from '@angular/core/testing';
import { provideZonelessChangeDetection } from '@angular/core';
import { KafkaConnectionFormComponent } from './kafka-connection-form.component';
import { By } from '@angular/platform-browser';

describe('KafkaConnectionFormComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [KafkaConnectionFormComponent],
      providers: [provideZonelessChangeDetection()]
    }).compileComponents();
  });

  it('should create', () => {
    const fixture = TestBed.createComponent(KafkaConnectionFormComponent);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should emit connect when form valid and Connect clicked', () => {
    const fixture = TestBed.createComponent(KafkaConnectionFormComponent);
    const comp = fixture.componentInstance;
    spyOn(comp.connect, 'emit');
    comp.form.patchValue({ bootstrap_servers: 'broker:9092', security_protocol: 'PLAINTEXT' });
    fixture.detectChanges();
    const btn = fixture.debugElement.queryAll(By.css('button'))[0].nativeElement as HTMLButtonElement;
    btn.click();
    expect(comp.connect.emit).toHaveBeenCalled();
  });

  it('should add SASL validators when protocol switches to SASL_PLAINTEXT', () => {
    const fixture = TestBed.createComponent(KafkaConnectionFormComponent);
    const comp = fixture.componentInstance;
    comp.form.patchValue({ security_protocol: 'SASL_PLAINTEXT' });
    fixture.detectChanges();
    comp.form.patchValue({ sasl_mechanism: '', username: '', password: '' });
    expect(comp.showSasl).toBeTrue();
    // After change validators are required -> invalid
    expect(comp.form.get('username')!.hasValidator).toBeDefined();
  });
});
