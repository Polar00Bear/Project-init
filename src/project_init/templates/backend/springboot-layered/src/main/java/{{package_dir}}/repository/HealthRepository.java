package {{ package_name }}.repository;

import org.springframework.stereotype.Repository;

@Repository
public class HealthRepository {

    public boolean reachable() {
        return true;
    }
}