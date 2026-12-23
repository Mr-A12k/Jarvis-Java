package com.jarvis.chat;

import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.*;

class ArithmeticTest {
    private final Arithmetic calculator = new Arithmetic();
    @Test void precedenceAndParentheses() { assertThat(calculator.answer("calculate: (25 * 4) / 2")).contains("Calculator result: 50"); }
    @Test void decimalAccuracy() { assertThat(calculator.answer("calculate: 0.1 + 0.2")).contains("Calculator result: 0.3"); }
    @Test void rejectsInjectionAndDivisionByZero() {
        assertThatThrownBy(() -> calculator.answer("calculate: System.exit(0)" )).hasMessageContaining("Use calculate:");
        assertThatThrownBy(() -> calculator.answer("calculate: 1/0")).hasMessageContaining("division by zero");
    }
    @Test void refusesMalformedAndDeepExpressions() {
        assertThatThrownBy(() -> calculator.answer("calculate: 2 3")).isInstanceOf(com.jarvis.common.ApiException.class);
        assertThatThrownBy(() -> calculator.answer("calculate: " + "(".repeat(30)+"1"+")".repeat(30))).isInstanceOf(com.jarvis.common.ApiException.class);
    }
    @Test void ordinaryQuestionsUseModel() { assertThat(calculator.answer("Explain quadratic equations")).isEmpty(); }
    @Test void bilingualAndCodeSwitchedArithmeticIsDeterministic() {
        assertThat(calculator.answer("கணக்கு: ௨௫ பெருக்கல் ௪ வகுத்தல் ௨")).contains("Calculator result: 50");
        assertThat(calculator.answer("what is 7 plus 5?")).contains("Calculator result: 12");
        assertThat(calculator.answer("கணக்கிடு 9 minus 4")).contains("Calculator result: 5");
        assertThat(calculator.answer("கணக்கு என்ன 18 கூட்டல் 6 எவ்வளவு?")).contains("Calculator result: 24");
        assertThat(calculator.answer("What is the weather today?")).isEmpty();
    }
    @Test void shortSpokenQuestionsAndOrdinaryProse() {
        assertThat(calculator.answer("தமிழில் மட்டும் பதில் சொல்லுங்கள். ஒன்று கூட்டல் ஒன்று எத்தனை? இலக்கத்தில் மட்டும் பதில் தரவும்.")).contains("Calculator result: 2");
        assertThat(calculator.answer("What is seven plus five?")).contains("Calculator result: 12");
        assertThat(calculator.answer("ஏழு minus இரண்டு")).contains("Calculator result: 5");
        assertThat(calculator.answer("What is len([1,2])?")).isEmpty();
        assertThat(calculator.answer("Explain a/b + c")).isEmpty();
        assertThat(calculator.answer("https://example.com/")).isEmpty();
    }
    @Test void calculatorDoesNotInvokeModel() {
        var fake=new ChatServiceTest.FakeProvider();
        var settings=ChatServiceTest.settings(java.time.Duration.ofSeconds(1));
        var service=new ChatService(fake,new PromptFactory(settings),settings);
        assertThat(service.complete(new ChatRequest("calculate: 6*7",null)).block()).isEqualTo("Calculator result: 42");
        assertThat(fake.calls).isZero();
    }
}
