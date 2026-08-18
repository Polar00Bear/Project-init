package {{ package_name }}.service;

import {{ package_name }}.repository.HealthRepository;
import org.springframework.stereotype.Service;

import java.util.Map;

@Service
public class HealthService {

    private final HealthRepository healthRepository;

    public HealthService(HealthRepository healthRepository) {
        this.healthRepository = healthRepository;
    }

    public Map<String, Object> getStatus() {
        return Map.of(
                "status", "ok",
                "repository", healthRepository.reachable()
        );
    }
}