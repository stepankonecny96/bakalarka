terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  required_version = ">= 1.0"
}

provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile
}

# --- VPC ---
resource "aws_vpc" "ollama" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "ollama-vpc"
  }
}

# --- Subnets ---
resource "aws_subnet" "public_1a" {
  vpc_id                  = aws_vpc.ollama.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${var.aws_region}a"
  map_public_ip_on_launch = true

  tags = {
    Name = "ollama-public-1a"
  }
}

resource "aws_subnet" "private_1b" {
  vpc_id            = aws_vpc.ollama.id
  cidr_block        = "10.0.2.0/24"
  availability_zone = "${var.aws_region}b"

  tags = {
    Name = "ollama-private-1b"
  }
}

# --- Internet Gateway ---
resource "aws_internet_gateway" "ollama" {
  vpc_id = aws_vpc.ollama.id

  tags = {
    Name = "ollama-igw"
  }
}

# --- Route Table ---
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.ollama.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.ollama.id
  }

  tags = {
    Name = "ollama-public-rt"
  }
}

resource "aws_route_table_association" "public_1a" {
  subnet_id      = aws_subnet.public_1a.id
  route_table_id = aws_route_table.public.id
}

# --- Security Groups ---
resource "aws_security_group" "ec2" {
  name        = "ollama-ec2-sg"
  description = "Security group for EC2 Ollama instance"
  vpc_id      = aws_vpc.ollama.id

  ingress {
    description = "Ollama from NLB (VPC CIDR)"
    from_port   = 11434
    to_port     = 11434
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = var.ssh_allowed_cidrs
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "ollama-ec2-sg"
  }
}

# --- Key Pair ---
resource "aws_key_pair" "ollama" {
  key_name   = "ollama-key"
  public_key = var.ssh_public_key
}

# --- EC2 Instance ---
resource "aws_instance" "ollama" {
  ami                    = var.ami_id
  instance_type          = "g5.xlarge"
  key_name               = aws_key_pair.ollama.key_name
  subnet_id              = aws_subnet.public_1a.id
  vpc_security_group_ids = [aws_security_group.ec2.id]

  root_block_device {
    volume_size = 100
    volume_type = "gp3"
  }

  user_data = file("${path.module}/../scripts/setup-gpu.sh")

  tags = {
    Name = "ollama-gpu-instance"
  }
}

# --- Network Load Balancer ---
resource "aws_lb" "ollama" {
  name               = "ollama-nlb"
  internal           = true
  load_balancer_type = "network"
  subnets            = [aws_subnet.public_1a.id, aws_subnet.private_1b.id]

  tags = {
    Name = "ollama-nlb"
  }
}

resource "aws_lb_target_group" "ollama" {
  name     = "ollama-nlb-tg"
  port     = 11434
  protocol = "TCP"
  vpc_id   = aws_vpc.ollama.id

  health_check {
    protocol            = "TCP"
    port                = "11434"
    interval            = 30
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }

  tags = {
    Name = "ollama-nlb-tg"
  }
}

resource "aws_lb_target_group_attachment" "ollama" {
  target_group_arn = aws_lb_target_group.ollama.arn
  target_id        = aws_instance.ollama.id
  port             = 11434
}

resource "aws_lb_listener" "ollama" {
  load_balancer_arn = aws_lb.ollama.arn
  port              = 80
  protocol          = "TCP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.ollama.arn
  }
}

# --- API Gateway ---
resource "aws_api_gateway_rest_api" "ollama" {
  name        = "ollama-api"
  description = "API Gateway for Ollama LLM"
}

resource "aws_api_gateway_vpc_link" "ollama" {
  name        = "ollama-vpc-link"
  target_arns = [aws_lb.ollama.arn]
}

resource "aws_api_gateway_resource" "proxy" {
  rest_api_id = aws_api_gateway_rest_api.ollama.id
  parent_id   = aws_api_gateway_rest_api.ollama.root_resource_id
  path_part   = "{proxy+}"
}

resource "aws_api_gateway_method" "proxy" {
  rest_api_id      = aws_api_gateway_rest_api.ollama.id
  resource_id      = aws_api_gateway_resource.proxy.id
  http_method      = "ANY"
  authorization    = "NONE"
  api_key_required = true

  request_parameters = {
    "method.request.path.proxy" = true
  }
}

resource "aws_api_gateway_integration" "proxy" {
  rest_api_id = aws_api_gateway_rest_api.ollama.id
  resource_id = aws_api_gateway_resource.proxy.id
  http_method = aws_api_gateway_method.proxy.http_method
  type        = "HTTP_PROXY"

  integration_http_method = "ANY"
  uri                     = "http://${aws_lb.ollama.dns_name}/{proxy}"
  connection_type         = "VPC_LINK"
  connection_id           = aws_api_gateway_vpc_link.ollama.id
  timeout_milliseconds    = 29000

  request_parameters = {
    "integration.request.path.proxy" = "method.request.path.proxy"
  }
}

resource "aws_api_gateway_deployment" "ollama" {
  rest_api_id = aws_api_gateway_rest_api.ollama.id

  depends_on = [aws_api_gateway_integration.proxy]

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_api_gateway_stage" "prod" {
  rest_api_id   = aws_api_gateway_rest_api.ollama.id
  deployment_id = aws_api_gateway_deployment.ollama.id
  stage_name    = "prod"
}

# --- API Key + Usage Plan ---
resource "aws_api_gateway_api_key" "ollama" {
  name    = "ollama-api-key"
  enabled = true
}

resource "aws_api_gateway_usage_plan" "ollama" {
  name = "ollama-usage-plan"

  api_stages {
    api_id = aws_api_gateway_rest_api.ollama.id
    stage  = aws_api_gateway_stage.prod.stage_name
  }

  throttle_settings {
    burst_limit = 10
    rate_limit  = 100
  }

  quota_settings {
    limit  = 10000
    period = "MONTH"
  }
}

resource "aws_api_gateway_usage_plan_key" "ollama" {
  key_id        = aws_api_gateway_api_key.ollama.id
  key_type      = "API_KEY"
  usage_plan_id = aws_api_gateway_usage_plan.ollama.id
}
