output "vpc_id" {
  value = aws_vpc.ollama.id
}

output "ec2_instance_id" {
  value = aws_instance.ollama.id
}

output "ec2_public_ip" {
  value = aws_instance.ollama.public_ip
}

output "nlb_dns_name" {
  value = aws_lb.ollama.dns_name
}

output "api_gateway_url" {
  value = "${aws_api_gateway_stage.prod.invoke_url}/{proxy+}"
}

output "api_key" {
  value     = aws_api_gateway_api_key.ollama.value
  sensitive = true
}
