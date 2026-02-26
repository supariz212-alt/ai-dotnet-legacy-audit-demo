using System;
using System.Data.SqlClient;
using System.Web.Mvc;

namespace LegacyApp.Controllers
{
    public class InvoiceController : Controller
    {
        // ❌ Same hardcoded connection string as CustomerController
        private readonly string _connStr = "Server=PROD-SQL01;Database=CustomerDB;User Id=sa;Password=P@ssw0rd123;";

        public ActionResult GenerateInvoice(int orderId)
        {
            // ❌ Duplicate email validation (also in CustomerController)
            // ❌ Business logic, PDF generation, email, DB all in one method
            dynamic order = null;

            using (var conn = new SqlConnection(_connStr))
            {
                conn.Open();
                var cmd = new SqlCommand(
                    $"SELECT o.*, c.Name, c.Email, c.Address FROM Orders o " +
                    $"JOIN Customers c ON c.CustomerId = o.CustomerId " +
                    $"WHERE o.OrderId = {orderId}", conn);

                var reader = cmd.ExecuteReader();
                if (reader.Read())
                {
                    order = new {
                        OrderId = reader["OrderId"],
                        Total = reader["Total"],
                        CustomerName = reader["Name"],
                        Email = reader["Email"],
                        Address = reader["Address"]
                    };
                }
            }

            if (order == null)
            {
                ViewBag.Error = "Order not found";
                return View("Error");
            }

            // ❌ Hardcoded tax rate business rule
            decimal taxRate = 0.13m;
            decimal total = Convert.ToDecimal(order.Total);
            decimal tax = total * taxRate;
            decimal grandTotal = total + tax;

            // ❌ Hardcoded SMTP config
            var smtpHost = "mail.company.com";
            var smtpPort = 587;
            var smtpUser = "invoices@company.com";
            var smtpPass = "Inv0ice!2024";

            // ❌ Sending email directly in controller
            try
            {
                using (var smtp = new System.Net.Mail.SmtpClient(smtpHost, smtpPort))
                {
                    smtp.Credentials = new System.Net.NetworkCredential(smtpUser, smtpPass);
                    var msg = new System.Net.Mail.MailMessage(
                        smtpUser,
                        order.Email,
                        $"Invoice #{order.OrderId}",
                        $"Dear {order.CustomerName}, your invoice total is ${grandTotal}"
                    );
                    smtp.Send(msg);
                }

                // ❌ Updating DB after email — not transactional
                using (var conn = new SqlConnection(_connStr))
                {
                    conn.Open();
                    var cmd = new SqlCommand(
                        $"UPDATE Orders SET InvoiceSent = 1, InvoiceSentAt = GETDATE() WHERE OrderId = {orderId}", conn);
                    cmd.ExecuteNonQuery();
                }
            }
            catch (Exception ex)
            {
                // ❌ Swallowing exception with no logging
                ViewBag.Error = "Email failed";
            }

            return View("Success");
        }

        // ❌ Duplicate discount logic (also hardcoded in CustomerController)
        public ActionResult ApplyDiscount(int orderId, string customerEmail)
        {
            decimal discount = 0;

            if (string.IsNullOrEmpty(customerEmail) || !customerEmail.Contains("@"))
            {
                return View("Error");
            }

            if (customerEmail.EndsWith("@vip-domain.com"))
            {
                discount = 0.20m;
            }
            else if (customerEmail.EndsWith("@partner.com"))
            {
                discount = 0.10m;
            }

            using (var conn = new SqlConnection(_connStr))
            {
                conn.Open();
                var cmd = new SqlCommand(
                    $"UPDATE Orders SET DiscountApplied = {discount} WHERE OrderId = {orderId}", conn);
                cmd.ExecuteNonQuery();
            }

            return RedirectToAction("GenerateInvoice", new { orderId });
        }
    }
}
