
// Driver Drowsiness Detection System

int buzzer = 8;
int led = 9;
int vibration = 10;
int waterPump = 11;

bool drowsy = false;

unsigned long alertStart = 0;

void setup() {

    Serial.begin(9600);

    pinMode(buzzer, OUTPUT);
    pinMode(led, OUTPUT);
    pinMode(vibration, OUTPUT);
    pinMode(waterPump, OUTPUT);

    digitalWrite(buzzer, LOW);
    digitalWrite(led, LOW);
    digitalWrite(vibration, LOW);
    digitalWrite(waterPump, LOW);
}

void loop() {

    if (Serial.available()) {

        char command = Serial.read();

        if (command == 'D') {

            if (!drowsy) {
                alertStart = millis();
            }

            drowsy = true;
        }

        else if (command == 'A') {

            drowsy = false;

            digitalWrite(buzzer, LOW);
            digitalWrite(led, LOW);
            digitalWrite(vibration, LOW);
            digitalWrite(waterPump, LOW);
        }
    }

    if (drowsy) {

        unsigned long elapsed = millis() - alertStart;

        // First level: Buzzer and LED
        digitalWrite(buzzer, HIGH);
        digitalWrite(led, HIGH);

        // Second level: Vibration
        if (elapsed >= 3000) {
            digitalWrite(vibration, HIGH);
        }

        // Third level: Water sprinkler
        if (elapsed >= 6000 && elapsed < 7000) {
            digitalWrite(waterPump, HIGH);
        }
        else {
            digitalWrite(waterPump, LOW);
        }
    }
}
