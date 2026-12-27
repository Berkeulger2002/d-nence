package com.bundle.orbit.config;

import org.junit.jupiter.api.Test;
import org.springframework.core.Ordered;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import static org.junit.jupiter.api.Assertions.assertEquals;

class OrbitCorsConfigurationTest {

    @Test
    void unauthorizedAdminResponseStillAllowsConfiguredOrigin() throws Exception {
        OrbitCorsConfiguration cors = new OrbitCorsConfiguration("http://localhost:5174");
        AdminAccessFilter admin = new AdminAccessFilter("correct-token");
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/api/admin/levels/calendar");
        request.setServletPath("/api/admin/levels/calendar");
        request.addHeader("Origin", "http://localhost:5174");
        request.addHeader("X-Orbit-Admin-Token", "wrong-token");
        MockHttpServletResponse response = new MockHttpServletResponse();

        assertEquals(Ordered.HIGHEST_PRECEDENCE, cors.orbitCorsFilter().getOrder());
        cors.orbitCorsFilter().getFilter().doFilter(request, response,
                (req, res) -> admin.doFilter(req, res, (nextReq, nextRes) -> {}));

        assertEquals(401, response.getStatus());
        assertEquals("http://localhost:5174", response.getHeader("Access-Control-Allow-Origin"));
    }
}
