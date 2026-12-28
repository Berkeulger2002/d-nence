package com.bundle.orbit.config;

import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class AdminAccessFilterTest {

    @Test
    void localDevelopmentAllowsAdminWithoutToken() throws Exception {
        AdminAccessFilter filter = new AdminAccessFilter("", true);
        MockHttpServletRequest request = adminRequest("127.0.0.1");
        MockHttpServletResponse response = new MockHttpServletResponse();
        AtomicBoolean continued = new AtomicBoolean();

        filter.doFilter(request, response, (req, res) -> continued.set(true));

        assertTrue(continued.get());
        assertEquals(200, response.getStatus());
    }

    @Test
    void remoteRequestStillRequiresToken() throws Exception {
        AdminAccessFilter filter = new AdminAccessFilter("", true);
        MockHttpServletRequest request = adminRequest("192.0.2.10");
        MockHttpServletResponse response = new MockHttpServletResponse();
        AtomicBoolean continued = new AtomicBoolean();

        filter.doFilter(request, response, (req, res) -> continued.set(true));

        assertFalse(continued.get());
        assertEquals(503, response.getStatus());
    }

    @Test
    void publishedConfigurationRequiresTokenOnLoopback() throws Exception {
        AdminAccessFilter filter = new AdminAccessFilter("correct-token", false);
        MockHttpServletRequest request = adminRequest("127.0.0.1");
        MockHttpServletResponse response = new MockHttpServletResponse();
        AtomicBoolean continued = new AtomicBoolean();

        filter.doFilter(request, response, (req, res) -> continued.set(true));

        assertFalse(continued.get());
        assertEquals(401, response.getStatus());
    }

    private MockHttpServletRequest adminRequest(String remoteAddress) {
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/api/admin/words");
        request.setServletPath("/api/admin/words");
        request.setRemoteAddr(remoteAddress);
        return request;
    }
}
