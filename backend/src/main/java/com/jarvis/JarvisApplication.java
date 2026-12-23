package com.jarvis;

import com.jarvis.config.JarvisProperties;
import com.jarvis.common.ApiException;
import com.jarvis.database.DatabaseStore;
import java.nio.file.Path;
import org.slf4j.LoggerFactory;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

@SpringBootApplication(exclude=org.springframework.boot.autoconfigure.security.reactive.ReactiveUserDetailsServiceAutoConfiguration.class)
@EnableConfigurationProperties(JarvisProperties.class)
public class JarvisApplication {
    public static void main(String[] args) {
        System.setProperty("java.awt.headless", "false");
        var app = new SpringApplication(JarvisApplication.class);
        app.setDefaultProperties(ProjectEnvironment.load(Path.of("")));
        app.addInitializers(context -> LocalServices.start(context.getEnvironment()));
        var context = app.run(args);
        var database = context.getBean(DatabaseStore.class);
        var log = LoggerFactory.getLogger(JarvisApplication.class);
        if (!database.configured()) {
            log.warn("Database settings missing. Check the project .env file.");
            return;
        }
        try {
            database.check();
            log.info("PostgreSQL connection and JARVIS database check succeeded.");
        } catch (ApiException ex) {
            log.warn("Database check failed. Check PostgreSQL, .env credentials and the JARVIS schema.");
        }
    }
}
